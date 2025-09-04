"""
Question generation service using LLM integration with RAG pipeline
"""
import logging
import asyncio
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from models.candidate import CandidateProfile, DifficultyLevel, ExperienceLevel
from models.question import (
    Question, QuestionCategory, QuestionType, QuestionCreate,
    QuestionGenerationRequest, QuestionGenerationResponse,
    QuestionSet, QuestionSetMetadata
)
from services.llm_client import LLMClientManager, LLMProvider, LLMResponse
from services.prompt_templates import PromptTemplateManager, PromptContext
from services.rag_retrieval import RAGRetrievalService, RetrievalContext

logger = logging.getLogger(__name__)


@dataclass
class QuestionGenerationConfig:
    """Configuration for question generation"""
    preferred_llm_provider: Optional[LLMProvider] = None
    max_retries: int = 3
    timeout_seconds: int = 120
    quality_threshold: float = 0.7
    use_rag_context: bool = True
    max_context_length: int = 2000
    questions_per_batch: int = 5


@dataclass
class GenerationResult:
    """Result of question generation attempt"""
    success: bool
    question: Optional[Question] = None
    error_message: Optional[str] = None
    quality_score: Optional[float] = None
    generation_time: float = 0.0
    llm_response: Optional[LLMResponse] = None


class QuestionValidator:
    """Validates generated questions for quality and appropriateness"""
    
    def __init__(self, llm_manager: LLMClientManager, prompt_manager: PromptTemplateManager):
        self.llm_manager = llm_manager
        self.prompt_manager = prompt_manager
    
    async def validate_question(self, 
                              question_text: str, 
                              context: PromptContext,
                              category: QuestionCategory,
                              difficulty: DifficultyLevel) -> Tuple[float, Dict[str, Any]]:
        """
        Validate a generated question and return quality score with feedback
        """
        try:
            # Build validation prompt
            validation_prompt = self.prompt_manager.get_validation_prompt(question_text, context)
            
            # Get validation from LLM
            response = await self.llm_manager.generate_with_fallback(
                prompt=validation_prompt,
                system_message="You are an expert interview question evaluator."
            )
            
            if not response.success:
                logger.error(f"Question validation failed: {response.error_message}")
                return 0.5, {"error": "Validation failed", "details": response.error_message}
            
            # Parse validation response
            try:
                validation_data = json.loads(response.content)
                quality_score = validation_data.get("overall_score", 50) / 100.0
                return quality_score, validation_data
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse validation response: {e}")
                return self._basic_validation(question_text, context, category, difficulty)
                
        except Exception as e:
            logger.error(f"Question validation error: {e}")
            return self._basic_validation(question_text, context, category, difficulty)
    
    def _basic_validation(self, 
                         question_text: str, 
                         context: PromptContext,
                         category: QuestionCategory,
                         difficulty: DifficultyLevel) -> Tuple[float, Dict[str, Any]]:
        """Basic validation when LLM validation fails"""
        score = 0.0
        feedback = {"validation_type": "basic", "checks": []}
        
        # Length check
        if 50 <= len(question_text) <= 1000:
            score += 0.2
            feedback["checks"].append("Length appropriate")
        else:
            feedback["checks"].append("Length may be inappropriate")
        
        # Question mark check
        if "?" in question_text:
            score += 0.2
            feedback["checks"].append("Contains question format")
        else:
            feedback["checks"].append("Missing question format")
        
        # Keyword relevance check
        question_lower = question_text.lower()
        relevant_keywords = context.key_skills + context.technologies
        keyword_matches = sum(1 for keyword in relevant_keywords if keyword.lower() in question_lower)
        
        if keyword_matches > 0:
            score += min(keyword_matches * 0.1, 0.3)
            feedback["checks"].append(f"Found {keyword_matches} relevant keywords")
        else:
            feedback["checks"].append("No relevant keywords found")
        
        return min(score, 1.0), feedback


class QuestionGenerator:
    """Main question generation service"""
    
    def __init__(self, 
                 llm_manager: LLMClientManager,
                 prompt_manager: PromptTemplateManager,
                 rag_service: Optional[RAGRetrievalService] = None,
                 config: Optional[QuestionGenerationConfig] = None):
        self.llm_manager = llm_manager
        self.prompt_manager = prompt_manager
        self.rag_service = rag_service
        self.config = config or QuestionGenerationConfig()
        self.validator = QuestionValidator(llm_manager, prompt_manager)
        
        # Question type mapping based on category
        self.category_type_mapping = {
            QuestionCategory.TECHNICAL_KNOWLEDGE: QuestionType.TECHNICAL_DEEP_DIVE,
            QuestionCategory.PROBLEM_SOLVING: QuestionType.CODING,
            QuestionCategory.SYSTEM_DESIGN: QuestionType.SCENARIO,
            QuestionCategory.BEHAVIORAL: QuestionType.OPEN_ENDED,
            QuestionCategory.EXPERIENCE_BASED: QuestionType.OPEN_ENDED,
            QuestionCategory.SITUATIONAL: QuestionType.SCENARIO,
            QuestionCategory.COMPANY_SPECIFIC: QuestionType.OPEN_ENDED
        }
    
    async def generate_question(self,
                              profile: CandidateProfile,
                              category: QuestionCategory,
                              difficulty: DifficultyLevel,
                              focus_area: Optional[str] = None) -> GenerationResult:
        """Generate a single question for the given parameters"""
        start_time = datetime.now()
        
        try:
            # Build prompt context
            context = await self._build_prompt_context(profile, category, focus_area)
            
            # Generate question using LLM
            generation_result = await self._generate_with_llm(context, category, difficulty, focus_area)
            
            if not generation_result.success:
                return generation_result
            
            # Validate the generated question
            quality_score, validation_details = await self.validator.validate_question(
                generation_result.question.content,
                context,
                category,
                difficulty
            )
            
            # Update question with validation results
            generation_result.quality_score = quality_score
            generation_result.question.relevance_score = quality_score
            
            # Calculate generation time
            generation_time = (datetime.now() - start_time).total_seconds()
            generation_result.generation_time = generation_time
            
            logger.info(f"Successfully generated {category} question with quality score: {quality_score:.2f}")
            return generation_result
            
        except Exception as e:
            logger.error(f"Question generation failed: {e}")
            return GenerationResult(
                success=False,
                error_message=str(e),
                generation_time=(datetime.now() - start_time).total_seconds()
            )
    
    async def _build_prompt_context(self,
                                  profile: CandidateProfile,
                                  category: QuestionCategory,
                                  focus_area: Optional[str] = None) -> PromptContext:
        """Build prompt context from candidate profile and RAG retrieval"""
        
        # Extract basic profile information
        key_skills = [skill.name for skill in profile.skills.technical[:10]]
        technologies = profile.skills.frameworks + profile.skills.tools
        previous_roles = [role.title for role in profile.experience.previous_roles[:5]]
        companies = [role.company for role in profile.experience.previous_roles[:5]]
        
        # Get relevant context from RAG if available
        relevant_context = ""
        if self.config.use_rag_context and self.rag_service:
            try:
                contexts = await self.rag_service.retrieve_for_question_generation(
                    profile=profile,
                    category=category,
                    difficulty=DifficultyLevel.MEDIUM,
                    focus_areas=[focus_area] if focus_area else None,
                    max_contexts=3
                )
                
                if contexts:
                    context_texts = [ctx.content for ctx in contexts[:3]]
                    relevant_context = "\n\n".join(context_texts)[:self.config.max_context_length]
                    
            except Exception as e:
                logger.warning(f"RAG context retrieval failed: {e}")
                relevant_context = "No specific context available from documents."
        
        # Build focus areas list
        focus_areas = []
        if focus_area:
            focus_areas.append(focus_area)
        
        return PromptContext(
            candidate_name=profile.personal_info.first_name + " " + profile.personal_info.last_name,
            experience_level=profile.target_role.level,
            target_role=profile.target_role.title,
            industry=profile.target_role.industry or "Technology",
            key_skills=key_skills,
            technologies=technologies[:10],
            previous_roles=previous_roles,
            companies=companies,
            relevant_context=relevant_context or "General professional background",
            focus_areas=focus_areas
        )
    
    async def _generate_with_llm(self,
                               context: PromptContext,
                               category: QuestionCategory,
                               difficulty: DifficultyLevel,
                               focus_area: Optional[str] = None) -> GenerationResult:
        """Generate question using LLM"""
        
        try:
            # Build prompt
            prompt = self.prompt_manager.build_prompt(category, context, difficulty, focus_area)
            system_prompt = self.prompt_manager.get_system_prompt(category)
            
            # Generate with LLM
            response = await self.llm_manager.generate_with_fallback(
                prompt=prompt,
                system_message=system_prompt,
                preferred_provider=self.config.preferred_llm_provider
            )
            
            if not response.success:
                return GenerationResult(
                    success=False,
                    error_message=f"LLM generation failed: {response.error_message}",
                    llm_response=response
                )
            
            # Parse and create question
            question = self._parse_llm_response(response.content, category, difficulty, context)
            
            return GenerationResult(
                success=True,
                question=question,
                llm_response=response
            )
            
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return GenerationResult(
                success=False,
                error_message=str(e)
            )
    
    def _parse_llm_response(self,
                          response_content: str,
                          category: QuestionCategory,
                          difficulty: DifficultyLevel,
                          context: PromptContext) -> Question:
        """Parse LLM response into Question object"""
        
        lines = response_content.strip().split('\n')
        question_text = ""
        rationale = ""
        suggested_answer = ""
        time_allocation = 15  # Default
        
        current_section = "question"
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Detect section headers
            if any(header in line.lower() for header in ["rationale:", "reasoning:", "why this question:"]):
                current_section = "rationale"
                continue
            elif any(header in line.lower() for header in ["answer approach:", "suggested answer:", "key points:"]):
                current_section = "answer"
                continue
            elif any(header in line.lower() for header in ["time:", "duration:", "minutes:"]):
                current_section = "time"
                continue
            
            # Add content to appropriate section
            if current_section == "question" and not question_text:
                # Take the first substantial line as the main question
                if len(line) > 20 and ('?' in line or line.endswith(':')):
                    question_text = line
            elif current_section == "rationale":
                rationale += line + " "
            elif current_section == "answer":
                suggested_answer += line + " "
            elif current_section == "time":
                # Try to extract time allocation
                import re
                time_match = re.search(r'(\d+)', line)
                if time_match:
                    time_allocation = int(time_match.group(1))
        
        # Fallback: use first substantial line if no question found
        if not question_text:
            for line in lines:
                if len(line.strip()) > 20:
                    question_text = line.strip()
                    break
        
        # Clean up extracted content
        question_text = question_text.strip()
        rationale = rationale.strip()[:1000]  # Limit length
        suggested_answer = suggested_answer.strip()[:2000]  # Limit length
        
        # Generate tags based on context
        tags = []
        tags.extend(context.key_skills[:3])
        tags.extend(context.technologies[:2])
        tags.append(category.value)
        tags.append(difficulty.value)
        
        return Question(
            id=str(uuid.uuid4()),
            category=category,
            type=self.category_type_mapping.get(category, QuestionType.OPEN_ENDED),
            difficulty=difficulty,
            content=question_text,
            rationale=rationale if rationale else None,
            suggested_answer=suggested_answer if suggested_answer else None,
            time_allocation=time_allocation,
            tags=[tag.lower() for tag in tags if tag],
            relevance_score=0.8,  # Will be updated by validation
            generated_at=datetime.now()
        )
    
    def _distribute_questions(self, 
                            categories: List[QuestionCategory], 
                            total_count: int) -> Dict[QuestionCategory, int]:
        """Distribute questions across categories"""
        
        if not categories:
            return {}
        
        # Base distribution
        base_count = total_count // len(categories)
        remainder = total_count % len(categories)
        
        distribution = {}
        for i, category in enumerate(categories):
            count = base_count
            if i < remainder:  # Distribute remainder to first categories
                count += 1
            distribution[category] = count
        
        return distribution
    
    def _get_difficulty_distribution(self,
                                   question_count: int,
                                   difficulty_distribution: Optional[Dict[DifficultyLevel, float]],
                                   experience_level: ExperienceLevel) -> List[DifficultyLevel]:
        """Get difficulty distribution for questions"""
        
        if difficulty_distribution:
            # Use provided distribution
            difficulties = []
            for difficulty, percentage in difficulty_distribution.items():
                count = int(question_count * percentage)
                difficulties.extend([difficulty] * count)
            
            # Handle rounding errors
            while len(difficulties) < question_count:
                difficulties.append(DifficultyLevel.MEDIUM)
            
            return difficulties[:question_count]
        
        # Default distribution based on experience level
        if experience_level in [ExperienceLevel.ENTRY, ExperienceLevel.JUNIOR]:
            # More easy questions for junior levels
            easy_count = max(1, question_count // 2)
            medium_count = question_count - easy_count
            hard_count = 0
        elif experience_level in [ExperienceLevel.MID, ExperienceLevel.SENIOR]:
            # Balanced distribution for mid-level
            easy_count = max(1, question_count // 4)
            medium_count = question_count - easy_count - (question_count // 4)
            hard_count = question_count // 4
        else:
            # More challenging questions for senior levels
            easy_count = max(1, question_count // 5)
            medium_count = question_count // 2
            hard_count = question_count - easy_count - medium_count
        
        difficulties = []
        difficulties.extend([DifficultyLevel.EASY] * easy_count)
        difficulties.extend([DifficultyLevel.MEDIUM] * medium_count)
        difficulties.extend([DifficultyLevel.HARD] * hard_count)
        
        return difficulties[:question_count]
    
    def _create_question_set_metadata(self, 
                                    questions: List[Question], 
                                    focus_areas: Optional[List[str]] = None) -> QuestionSetMetadata:
        """Create metadata for question set"""
        
        if not questions:
            return QuestionSetMetadata(
                total_questions=0,
                category_counts={},
                average_difficulty=0.0,
                estimated_duration=0,
                focus_areas=focus_areas or []
            )
        
        # Count questions by category
        category_counts = {}
        for question in questions:
            category = question.category
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Calculate average difficulty
        difficulty_values = {
            DifficultyLevel.EASY: 1.0,
            DifficultyLevel.MEDIUM: 2.0,
            DifficultyLevel.HARD: 3.0
        }
        
        total_difficulty = sum(difficulty_values.get(q.difficulty, 2.0) for q in questions)
        average_difficulty = total_difficulty / len(questions)
        
        # Estimate total duration
        estimated_duration = sum(q.time_allocation or 15 for q in questions)
        
        return QuestionSetMetadata(
            total_questions=len(questions),
            category_counts=category_counts,
            average_difficulty=average_difficulty,
            estimated_duration=estimated_duration,
            focus_areas=focus_areas or []
        )