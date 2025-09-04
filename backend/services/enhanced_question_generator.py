"""
Enhanced question generation service with batch processing, progress tracking, and WebSocket integration
"""
import logging
import asyncio
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum

from models.candidate import CandidateProfile, DifficultyLevel, ExperienceLevel
from models.question import (
    Question, QuestionCategory, QuestionType, QuestionCreate,
    QuestionGenerationRequest, QuestionGenerationResponse,
    QuestionSet, QuestionSetMetadata
)
from services.question_generator import QuestionGenerator, QuestionGenerationConfig, GenerationResult
from services.llm_client import LLMClientManager, LLMProvider
from services.prompt_templates import PromptTemplateManager
from services.rag_retrieval import RAGRetrievalService
from app.websocket.manager import ConnectionManager

logger = logging.getLogger(__name__)


class GenerationStatus(str, Enum):
    """Status of question generation process"""
    PENDING = "pending"
    INITIALIZING = "initializing"
    RETRIEVING_CONTEXT = "retrieving_context"
    GENERATING_QUESTIONS = "generating_questions"
    POST_PROCESSING = "post_processing"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class GenerationProgress:
    """Progress tracking for question generation"""
    request_id: str
    profile_id: str
    status: GenerationStatus
    current_step: str
    total_steps: int
    completed_steps: int
    current_category: Optional[QuestionCategory] = None
    questions_generated: int = 0
    total_questions_target: int = 0
    processing_time: float = 0.0
    error_message: Optional[str] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
    
    @property
    def progress_percentage(self) -> float:
        """Calculate progress percentage"""
        if self.total_steps == 0:
            return 0.0
        return min((self.completed_steps / self.total_steps) * 100, 100.0)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "request_id": self.request_id,
            "profile_id": self.profile_id,
            "status": self.status.value,
            "current_step": self.current_step,
            "total_steps": self.total_steps,
            "completed_steps": self.completed_steps,
            "current_category": self.current_category.value if self.current_category else None,
            "questions_generated": self.questions_generated,
            "total_questions_target": self.total_questions_target,
            "progress_percentage": self.progress_percentage,
            "processing_time": self.processing_time,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


@dataclass
class BatchGenerationConfig:
    """Configuration for batch question generation"""
    batch_size: int = 3
    max_concurrent_batches: int = 2
    retry_failed_questions: bool = True
    max_retries_per_question: int = 2
    quality_threshold: float = 0.7
    enable_progress_tracking: bool = True
    websocket_updates: bool = True
    post_processing_enabled: bool = True
    validation_enabled: bool = True


class QuestionPostProcessor:
    """Post-processes generated questions for quality and consistency"""
    
    def __init__(self, llm_manager: LLMClientManager):
        self.llm_manager = llm_manager
    
    async def process_question_batch(self, 
                                   questions: List[Question],
                                   profile: CandidateProfile) -> List[Question]:
        """Post-process a batch of questions"""
        processed_questions = []
        
        for question in questions:
            try:
                processed_question = await self._process_single_question(question, profile)
                processed_questions.append(processed_question)
            except Exception as e:
                logger.error(f"Failed to post-process question {question.id}: {e}")
                # Keep original question if processing fails
                processed_questions.append(question)
        
        return processed_questions
    
    async def _process_single_question(self, 
                                     question: Question, 
                                     profile: CandidateProfile) -> Question:
        """Post-process a single question"""
        # Enhance question content
        enhanced_content = await self._enhance_question_content(question.content, question.category)
        
        # Generate better rationale if missing or poor quality
        if not question.rationale or len(question.rationale) < 50:
            enhanced_rationale = await self._generate_rationale(question, profile)
            question.rationale = enhanced_rationale
        
        # Improve suggested answer if needed
        if not question.suggested_answer or len(question.suggested_answer) < 100:
            enhanced_answer = await self._generate_suggested_answer(question, profile)
            question.suggested_answer = enhanced_answer
        
        # Update content if enhanced
        if enhanced_content and enhanced_content != question.content:
            question.content = enhanced_content
        
        # Adjust time allocation based on complexity
        question.time_allocation = self._calculate_time_allocation(question)
        
        return question
    
    async def _enhance_question_content(self, content: str, category: QuestionCategory) -> Optional[str]:
        """Enhance question content for clarity and specificity"""
        if len(content) > 500:  # Skip if already detailed
            return None
        
        enhancement_prompt = f"""
        Improve the following interview question to make it more specific, clear, and engaging:
        
        Original Question: {content}
        Category: {category.value}
        
        Requirements:
        1. Make the question more specific and actionable
        2. Ensure it's clear and unambiguous
        3. Keep the core intent intact
        4. Make it more engaging for the candidate
        5. Ensure it's appropriate for the category
        
        Return only the improved question text, nothing else.
        """
        
        try:
            response = await self.llm_manager.generate_with_fallback(
                prompt=enhancement_prompt,
                system_message="You are an expert at crafting clear, specific interview questions."
            )
            
            if response.success and response.content.strip():
                enhanced = response.content.strip()
                # Basic validation
                if len(enhanced) > 20 and '?' in enhanced:
                    return enhanced
        except Exception as e:
            logger.error(f"Failed to enhance question content: {e}")
        
        return None
    
    async def _generate_rationale(self, question: Question, profile: CandidateProfile) -> str:
        """Generate rationale for why this question is relevant"""
        rationale_prompt = f"""
        Generate a clear rationale explaining why this interview question is relevant for the candidate:
        
        Question: {question.content}
        Category: {question.category.value}
        Difficulty: {question.difficulty.value}
        
        Candidate Profile:
        - Target Role: {profile.target_role.title}
        - Experience Level: {profile.target_role.level.value}
        - Key Skills: {', '.join([skill.name for skill in profile.skills.technical[:5]])}
        
        Provide a 2-3 sentence rationale explaining:
        1. What competency this question assesses
        2. Why it's relevant to their target role
        3. How it relates to their background
        
        Keep it concise and professional.
        """
        
        try:
            response = await self.llm_manager.generate_with_fallback(
                prompt=rationale_prompt,
                system_message="You are an expert interview coach explaining question relevance."
            )
            
            if response.success:
                return response.content.strip()
        except Exception as e:
            logger.error(f"Failed to generate rationale: {e}")
        
        # Fallback rationale
        return f"This {question.category.value} question assesses relevant competencies for the {profile.target_role.title} role at {profile.target_role.level.value} level."
    
    async def _generate_suggested_answer(self, question: Question, profile: CandidateProfile) -> str:
        """Generate suggested answer approach"""
        answer_prompt = f"""
        Provide a suggested answer approach for this interview question:
        
        Question: {question.content}
        Category: {question.category.value}
        
        Candidate Context:
        - Target Role: {profile.target_role.title}
        - Experience Level: {profile.target_role.level.value}
        
        Provide:
        1. Key points to cover in the answer
        2. Structure or framework to use
        3. Specific examples or areas to focus on
        4. What the interviewer is looking for
        
        Keep it practical and actionable (3-4 bullet points).
        """
        
        try:
            response = await self.llm_manager.generate_with_fallback(
                prompt=answer_prompt,
                system_message="You are an interview coach providing answer guidance."
            )
            
            if response.success:
                return response.content.strip()
        except Exception as e:
            logger.error(f"Failed to generate suggested answer: {e}")
        
        # Fallback answer
        return f"Focus on providing specific examples from your experience that demonstrate relevant skills and competencies for the {profile.target_role.title} role."
    
    def _calculate_time_allocation(self, question: Question) -> int:
        """Calculate appropriate time allocation for question"""
        base_times = {
            QuestionCategory.TECHNICAL_KNOWLEDGE: 12,
            QuestionCategory.PROBLEM_SOLVING: 20,
            QuestionCategory.SYSTEM_DESIGN: 30,
            QuestionCategory.BEHAVIORAL: 10,
            QuestionCategory.EXPERIENCE_BASED: 15,
            QuestionCategory.SITUATIONAL: 12,
            QuestionCategory.COMPANY_SPECIFIC: 8
        }
        
        difficulty_multipliers = {
            DifficultyLevel.EASY: 0.8,
            DifficultyLevel.MEDIUM: 1.0,
            DifficultyLevel.HARD: 1.3
        }
        
        base_time = base_times.get(question.category, 15)
        multiplier = difficulty_multipliers.get(question.difficulty, 1.0)
        
        return int(base_time * multiplier)


class EnhancedQuestionGenerationService:
    """Enhanced question generation service with batch processing and progress tracking"""
    
    def __init__(self,
                 llm_manager: LLMClientManager,
                 prompt_manager: PromptTemplateManager,
                 rag_service: RAGRetrievalService,
                 websocket_manager: ConnectionManager,
                 config: Optional[BatchGenerationConfig] = None):
        self.llm_manager = llm_manager
        self.prompt_manager = prompt_manager
        self.rag_service = rag_service
        self.websocket_manager = websocket_manager
        self.config = config or BatchGenerationConfig()
        
        # Initialize core question generator
        self.question_generator = QuestionGenerator(
            llm_manager=llm_manager,
            prompt_manager=prompt_manager,
            rag_service=rag_service,
            config=QuestionGenerationConfig(
                quality_threshold=self.config.quality_threshold,
                max_retries=self.config.max_retries_per_question
            )
        )
        
        # Initialize post-processor
        self.post_processor = QuestionPostProcessor(llm_manager)
        
        # Track active generation processes
        self.active_generations: Dict[str, GenerationProgress] = {}
    
    async def generate_question_set_with_progress(self,
                                                request: QuestionGenerationRequest,
                                                profile: CandidateProfile,
                                                session_id: Optional[str] = None,
                                                progress_callback: Optional[Callable[[GenerationProgress], None]] = None) -> QuestionGenerationResponse:
        """
        Generate question set with detailed progress tracking and WebSocket updates
        """
        start_time = datetime.now()
        request_id = str(uuid.uuid4())
        
        # Initialize progress tracking
        progress = GenerationProgress(
            request_id=request_id,
            profile_id=request.profile_id,
            status=GenerationStatus.PENDING,
            current_step="Initializing generation process",
            total_steps=self._calculate_total_steps(request),
            completed_steps=0,
            total_questions_target=request.question_count
        )
        
        self.active_generations[request_id] = progress
        
        try:
            # Send initial progress update
            await self._update_progress(progress, session_id, progress_callback)
            
            # Step 1: Initialize and validate
            progress.status = GenerationStatus.INITIALIZING
            progress.current_step = "Validating request and initializing services"
            await self._update_progress(progress, session_id, progress_callback)
            
            # Validate request
            if not await self._validate_generation_request(request, profile):
                raise ValueError("Invalid generation request or profile")
            
            progress.completed_steps += 1
            await self._update_progress(progress, session_id, progress_callback)
            
            # Step 2: Retrieve context from documents
            progress.status = GenerationStatus.RETRIEVING_CONTEXT
            progress.current_step = "Retrieving relevant context from documents"
            await self._update_progress(progress, session_id, progress_callback)
            
            context_cache = await self._retrieve_context_for_categories(
                profile, request.categories, request.focus_areas
            )
            
            progress.completed_steps += 1
            await self._update_progress(progress, session_id, progress_callback)
            
            # Step 3: Generate questions in batches
            progress.status = GenerationStatus.GENERATING_QUESTIONS
            progress.current_step = "Generating questions by category"
            await self._update_progress(progress, session_id, progress_callback)
            
            all_questions = await self._generate_questions_in_batches(
                request, profile, context_cache, progress, session_id, progress_callback
            )
            
            # Step 4: Post-processing
            if self.config.post_processing_enabled:
                progress.status = GenerationStatus.POST_PROCESSING
                progress.current_step = "Enhancing question quality and consistency"
                await self._update_progress(progress, session_id, progress_callback)
                
                all_questions = await self._post_process_questions(
                    all_questions, profile, progress, session_id, progress_callback
                )
                
                progress.completed_steps += 1
                await self._update_progress(progress, session_id, progress_callback)
            
            # Step 5: Final validation
            if self.config.validation_enabled:
                progress.status = GenerationStatus.VALIDATING
                progress.current_step = "Performing final quality validation"
                await self._update_progress(progress, session_id, progress_callback)
                
                all_questions = await self._validate_final_questions(
                    all_questions, profile, progress, session_id, progress_callback
                )
                
                progress.completed_steps += 1
                await self._update_progress(progress, session_id, progress_callback)
            
            # Create question set
            metadata = self.question_generator._create_question_set_metadata(
                all_questions, request.focus_areas
            )
            
            question_set = QuestionSet(
                id=str(uuid.uuid4()),
                profile_id=request.profile_id,
                questions=all_questions,
                metadata=metadata,
                created_at=datetime.now()
            )
            
            # Final progress update
            progress.status = GenerationStatus.COMPLETED
            progress.current_step = "Question generation completed successfully"
            progress.completed_steps = progress.total_steps
            progress.questions_generated = len(all_questions)
            progress.processing_time = (datetime.now() - start_time).total_seconds()
            
            await self._update_progress(progress, session_id, progress_callback)
            
            # Clean up
            del self.active_generations[request_id]
            
            logger.info(f"Successfully generated {len(all_questions)} questions in {progress.processing_time:.2f} seconds")
            
            return QuestionGenerationResponse(
                request_id=request_id,
                profile_id=request.profile_id,
                status="completed",
                question_set_id=question_set.id,
                generated_count=len(all_questions),
                processing_time=progress.processing_time,
                created_at=datetime.now()
            )
            
        except Exception as e:
            # Handle errors
            progress.status = GenerationStatus.FAILED
            progress.error_message = str(e)
            progress.processing_time = (datetime.now() - start_time).total_seconds()
            
            await self._update_progress(progress, session_id, progress_callback)
            
            logger.error(f"Question generation failed: {e}")
            
            # Clean up
            if request_id in self.active_generations:
                del self.active_generations[request_id]
            
            return QuestionGenerationResponse(
                request_id=request_id,
                profile_id=request.profile_id,
                status="failed",
                message=str(e),
                processing_time=progress.processing_time,
                created_at=datetime.now()
            )
    
    async def _generate_questions_in_batches(self,
                                           request: QuestionGenerationRequest,
                                           profile: CandidateProfile,
                                           context_cache: Dict[QuestionCategory, List[str]],
                                           progress: GenerationProgress,
                                           session_id: Optional[str],
                                           progress_callback: Optional[Callable]) -> List[Question]:
        """Generate questions in batches with progress tracking"""
        
        # Distribute questions across categories
        questions_per_category = self.question_generator._distribute_questions(
            request.categories, request.question_count
        )
        
        all_questions = []
        category_index = 0
        
        for category, count in questions_per_category.items():
            category_index += 1
            progress.current_category = category
            progress.current_step = f"Generating {category.value} questions ({category_index}/{len(questions_per_category)})"
            await self._update_progress(progress, session_id, progress_callback)
            
            # Get difficulty distribution for this category
            difficulties = self.question_generator._get_difficulty_distribution(
                count, request.difficulty_distribution, profile.target_role.level
            )
            
            # Generate questions for this category in batches
            category_questions = []
            batch_size = min(self.config.batch_size, count)
            
            for i in range(0, len(difficulties), batch_size):
                batch_difficulties = difficulties[i:i + batch_size]
                
                # Create generation tasks for this batch
                batch_tasks = []
                for difficulty in batch_difficulties:
                    focus_area = None
                    if request.focus_areas:
                        focus_area = request.focus_areas[len(batch_tasks) % len(request.focus_areas)]
                    
                    task = self.question_generator.generate_question(
                        profile, category, difficulty, focus_area
                    )
                    batch_tasks.append(task)
                
                # Execute batch
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                # Process results
                for result in batch_results:
                    if isinstance(result, Exception):
                        logger.error(f"Question generation task failed: {result}")
                        continue
                    
                    if result.success and result.question:
                        category_questions.append(result.question)
                        progress.questions_generated += 1
                        
                        # Update progress after each question
                        await self._update_progress(progress, session_id, progress_callback)
                    else:
                        logger.warning(f"Question generation failed: {result.error_message}")
                
                # Small delay between batches to prevent overwhelming the LLM
                await asyncio.sleep(0.5)
            
            all_questions.extend(category_questions)
            progress.completed_steps += 1
            await self._update_progress(progress, session_id, progress_callback)
        
        return all_questions
    
    async def _post_process_questions(self,
                                    questions: List[Question],
                                    profile: CandidateProfile,
                                    progress: GenerationProgress,
                                    session_id: Optional[str],
                                    progress_callback: Optional[Callable]) -> List[Question]:
        """Post-process questions in batches"""
        
        processed_questions = []
        batch_size = self.config.batch_size
        
        for i in range(0, len(questions), batch_size):
            batch = questions[i:i + batch_size]
            
            progress.current_step = f"Post-processing questions batch {i//batch_size + 1}/{(len(questions) + batch_size - 1)//batch_size}"
            await self._update_progress(progress, session_id, progress_callback)
            
            processed_batch = await self.post_processor.process_question_batch(batch, profile)
            processed_questions.extend(processed_batch)
            
            # Small delay between batches
            await asyncio.sleep(0.3)
        
        return processed_questions
    
    async def _validate_final_questions(self,
                                      questions: List[Question],
                                      profile: CandidateProfile,
                                      progress: GenerationProgress,
                                      session_id: Optional[str],
                                      progress_callback: Optional[Callable]) -> List[Question]:
        """Perform final validation on questions"""
        
        validated_questions = []
        
        for i, question in enumerate(questions):
            progress.current_step = f"Validating question {i + 1}/{len(questions)}"
            await self._update_progress(progress, session_id, progress_callback)
            
            # Basic validation
            if self._is_question_valid(question):
                validated_questions.append(question)
            else:
                logger.warning(f"Question failed validation: {question.id}")
        
        return validated_questions
    
    def _is_question_valid(self, question: Question) -> bool:
        """Basic question validation"""
        if not question.content or len(question.content.strip()) < 10:
            return False
        
        if not question.rationale or len(question.rationale.strip()) < 20:
            return False
        
        if question.relevance_score < self.config.quality_threshold:
            return False
        
        return True
    
    async def _retrieve_context_for_categories(self,
                                             profile: CandidateProfile,
                                             categories: List[QuestionCategory],
                                             focus_areas: Optional[List[str]]) -> Dict[QuestionCategory, List[str]]:
        """Retrieve relevant context for each category"""
        
        context_cache = {}
        
        for category in categories:
            try:
                contexts = await self.rag_service.retrieve_for_question_generation(
                    profile=profile,
                    category=category,
                    difficulty=DifficultyLevel.MEDIUM,
                    focus_areas=focus_areas,
                    max_contexts=3
                )
                
                context_texts = [ctx.content for ctx in contexts]
                context_cache[category] = context_texts
                
            except Exception as e:
                logger.error(f"Failed to retrieve context for {category}: {e}")
                context_cache[category] = []
        
        return context_cache
    
    async def _validate_generation_request(self,
                                         request: QuestionGenerationRequest,
                                         profile: CandidateProfile) -> bool:
        """Validate generation request"""
        if not request.categories:
            return False
        
        if request.question_count < 1 or request.question_count > 100:
            return False
        
        if not profile.target_role or not profile.target_role.title:
            return False
        
        return True
    
    def _calculate_total_steps(self, request: QuestionGenerationRequest) -> int:
        """Calculate total steps for progress tracking"""
        steps = 2  # Initialize + retrieve context
        steps += len(request.categories)  # One step per category
        
        if self.config.post_processing_enabled:
            steps += 1
        
        if self.config.validation_enabled:
            steps += 1
        
        return steps
    
    async def _update_progress(self,
                             progress: GenerationProgress,
                             session_id: Optional[str],
                             progress_callback: Optional[Callable]):
        """Update progress and send notifications"""
        
        # Update processing time
        progress.processing_time = (datetime.now() - progress.created_at).total_seconds()
        
        # Call progress callback if provided
        if progress_callback:
            try:
                progress_callback(progress)
            except Exception as e:
                logger.error(f"Progress callback failed: {e}")
        
        # Send WebSocket update if enabled and session provided
        if self.config.websocket_updates and session_id:
            try:
                await self.websocket_manager.send_message(
                    session_id,
                    "question_generation_progress",
                    progress.to_dict()
                )
            except Exception as e:
                logger.error(f"Failed to send WebSocket progress update: {e}")
    
    def get_generation_progress(self, request_id: str) -> Optional[GenerationProgress]:
        """Get current progress for a generation request"""
        return self.active_generations.get(request_id)
    
    def get_active_generations(self) -> List[GenerationProgress]:
        """Get all active generation processes"""
        return list(self.active_generations.values())
    
    async def cancel_generation(self, request_id: str) -> bool:
        """Cancel an active generation process"""
        if request_id in self.active_generations:
            progress = self.active_generations[request_id]
            progress.status = GenerationStatus.FAILED
            progress.error_message = "Generation cancelled by user"
            
            del self.active_generations[request_id]
            logger.info(f"Cancelled generation request: {request_id}")
            return True
        
        return False