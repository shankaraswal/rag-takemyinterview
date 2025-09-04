"""
RAG (Retrieval-Augmented Generation) retrieval system for context-aware question generation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass
from collections import defaultdict
import re
import math

from models.candidate import CandidateProfile, ExperienceLevel, DifficultyLevel
from models.document import DocumentChunk, EntityType
from models.question import QuestionCategory
from services.vector_database import VectorDatabase

logger = logging.getLogger(__name__)


@dataclass
class RetrievalContext:
    """Context information for RAG retrieval"""
    chunk_id: str
    content: str
    relevance_score: float
    diversity_score: float
    importance_score: float
    final_score: float
    source_document: str
    metadata: Dict[str, Any]


@dataclass
class QueryEnhancement:
    """Enhanced query with profile-based context"""
    original_query: str
    enhanced_query: str
    profile_keywords: List[str]
    category_keywords: List[str]
    experience_keywords: List[str]


class RAGRetriever:
    """
    Advanced RAG retrieval system that combines semantic search with profile-aware ranking
    """
    
    def __init__(self, vector_db: VectorDatabase):
        self.vector_db = vector_db
        
        # Category-specific keywords for query enhancement
        self.category_keywords = {
            QuestionCategory.TECHNICAL_KNOWLEDGE: [
                "programming", "coding", "development", "software", "technology", "framework",
                "algorithm", "data structure", "database", "API", "architecture", "design pattern"
            ],
            QuestionCategory.PROBLEM_SOLVING: [
                "problem", "solution", "challenge", "debug", "troubleshoot", "optimize",
                "analyze", "approach", "methodology", "strategy", "critical thinking"
            ],
            QuestionCategory.SYSTEM_DESIGN: [
                "system", "architecture", "scalability", "performance", "distributed",
                "microservices", "database design", "load balancing", "caching", "infrastructure"
            ],
            QuestionCategory.BEHAVIORAL: [
                "teamwork", "leadership", "communication", "conflict", "collaboration",
                "management", "mentoring", "feedback", "decision making", "time management"
            ],
            QuestionCategory.EXPERIENCE_BASED: [
                "experience", "project", "role", "responsibility", "achievement", "accomplishment",
                "challenge", "learning", "growth", "career", "previous", "worked on"
            ],
            QuestionCategory.SITUATIONAL: [
                "situation", "scenario", "handle", "approach", "decision", "priority",
                "deadline", "pressure", "conflict resolution", "crisis management"
            ],
            QuestionCategory.COMPANY_SPECIFIC: [
                "company", "organization", "culture", "values", "mission", "goals",
                "industry", "business", "market", "competitive advantage"
            ]
        }
        
        # Experience level modifiers for scoring
        self.experience_multipliers = {
            ExperienceLevel.ENTRY: {"recent": 1.5, "basic": 1.3, "learning": 1.2},
            ExperienceLevel.JUNIOR: {"project": 1.3, "team": 1.2, "development": 1.2},
            ExperienceLevel.MID: {"leadership": 1.2, "architecture": 1.3, "mentoring": 1.2},
            ExperienceLevel.SENIOR: {"leadership": 1.4, "architecture": 1.4, "strategy": 1.3},
            ExperienceLevel.LEAD: {"management": 1.5, "strategy": 1.4, "vision": 1.3},
            ExperienceLevel.PRINCIPAL: {"architecture": 1.5, "innovation": 1.4, "technical leadership": 1.4},
            ExperienceLevel.EXECUTIVE: {"strategy": 1.5, "vision": 1.5, "organizational": 1.4}
        }
    
    def enhance_query(self, 
                     query: str, 
                     profile: CandidateProfile, 
                     category: QuestionCategory) -> QueryEnhancement:
        """
        Enhance the query with profile-specific context and category keywords
        
        Args:
            query: Original search query
            profile: Candidate profile for context
            category: Question category for targeted enhancement
            
        Returns:
            QueryEnhancement object with enhanced query and metadata
        """
        try:
            # Extract profile-specific keywords
            profile_keywords = self._extract_profile_keywords(profile)
            
            # Get category-specific keywords
            category_keywords = self.category_keywords.get(category, [])
            
            # Get experience-level keywords
            experience_keywords = self._get_experience_keywords(profile.target_role.level)
            
            # Build enhanced query
            enhanced_parts = [query]
            
            # Add relevant profile keywords (top 5)
            top_profile_keywords = profile_keywords[:5]
            if top_profile_keywords:
                enhanced_parts.append(" ".join(top_profile_keywords))
            
            # Add relevant category keywords (top 3)
            relevant_category_keywords = category_keywords[:3]
            if relevant_category_keywords:
                enhanced_parts.append(" ".join(relevant_category_keywords))
            
            # Add experience keywords
            if experience_keywords:
                enhanced_parts.append(" ".join(experience_keywords[:2]))
            
            enhanced_query = " ".join(enhanced_parts)
            
            return QueryEnhancement(
                original_query=query,
                enhanced_query=enhanced_query,
                profile_keywords=profile_keywords,
                category_keywords=category_keywords,
                experience_keywords=experience_keywords
            )
            
        except Exception as e:
            logger.error(f"Query enhancement failed: {e}")
            # Return original query if enhancement fails
            return QueryEnhancement(
                original_query=query,
                enhanced_query=query,
                profile_keywords=[],
                category_keywords=[],
                experience_keywords=[]
            )
    
    def retrieve_context(self, 
                        query: str,
                        profile: CandidateProfile,
                        category: QuestionCategory,
                        max_results: int = 10,
                        diversity_threshold: float = 0.7,
                        min_relevance: float = 0.3) -> List[RetrievalContext]:
        """
        Retrieve relevant context chunks for question generation
        
        Args:
            query: Search query for context retrieval
            profile: Candidate profile for personalization
            category: Question category for targeted retrieval
            max_results: Maximum number of results to return
            diversity_threshold: Threshold for diversity filtering
            min_relevance: Minimum relevance score threshold
            
        Returns:
            List of RetrievalContext objects ranked by final score
        """
        try:
            # Enhance query with profile context
            enhanced_query = self.enhance_query(query, profile, category)
            
            # Perform initial semantic search
            search_results = self.vector_db.search(
                query=enhanced_query.enhanced_query,
                k=max_results * 3,  # Get more results for filtering
                min_score=min_relevance
            )
            
            if not search_results:
                logger.warning(f"No search results found for query: {query}")
                return []
            
            # Convert to RetrievalContext objects
            contexts = []
            for chunk_id, similarity_score, metadata in search_results:
                context = RetrievalContext(
                    chunk_id=chunk_id,
                    content=metadata.get('content', ''),
                    relevance_score=similarity_score,
                    diversity_score=0.0,  # Will be calculated later
                    importance_score=0.0,  # Will be calculated later
                    final_score=0.0,  # Will be calculated later
                    source_document=metadata.get('metadata', {}).get('document_id', 'unknown'),
                    metadata=metadata
                )
                contexts.append(context)
            
            # Calculate importance scores
            contexts = self._calculate_importance_scores(contexts, profile, category)
            
            # Apply diversity ranking
            contexts = self._apply_diversity_ranking(contexts, diversity_threshold)
            
            # Calculate final scores and re-rank
            contexts = self._calculate_final_scores(contexts, profile, category)
            
            # Sort by final score and return top results
            contexts.sort(key=lambda x: x.final_score, reverse=True)
            
            logger.info(f"Retrieved {len(contexts[:max_results])} context chunks for query: {query[:50]}...")
            return contexts[:max_results]
            
        except Exception as e:
            logger.error(f"Context retrieval failed: {e}")
            return []
    
    def _extract_profile_keywords(self, profile: CandidateProfile) -> List[str]:
        """Extract relevant keywords from candidate profile"""
        keywords = []
        
        # Technical skills
        for skill in profile.skills.technical:
            keywords.append(skill.name.lower())
        
        # Frameworks and tools
        keywords.extend([fw.lower() for fw in profile.skills.frameworks])
        keywords.extend([tool.lower() for tool in profile.skills.tools])
        
        # Current and target roles
        if profile.experience.current_role:
            keywords.append(profile.experience.current_role.lower())
        keywords.append(profile.target_role.title.lower())
        
        # Previous roles
        for role in profile.experience.previous_roles:
            keywords.append(role.title.lower())
            keywords.append(role.company.lower())
            keywords.extend([tech.lower() for tech in role.technologies])
        
        # Industry and company info
        if profile.target_role.industry:
            keywords.append(profile.target_role.industry.lower())
        if profile.experience.current_company:
            keywords.append(profile.experience.current_company.lower())
        
        # Remove duplicates and sort by relevance (frequency)
        keyword_counts = defaultdict(int)
        for keyword in keywords:
            if len(keyword) > 2:  # Filter out very short keywords
                keyword_counts[keyword] += 1
        
        # Sort by frequency and return
        sorted_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)
        return [keyword for keyword, _ in sorted_keywords]
    
    def _get_experience_keywords(self, experience_level: ExperienceLevel) -> List[str]:
        """Get keywords relevant to experience level"""
        level_keywords = {
            ExperienceLevel.ENTRY: ["learning", "basic", "introduction", "fundamentals", "getting started"],
            ExperienceLevel.JUNIOR: ["development", "implementation", "coding", "project work", "team collaboration"],
            ExperienceLevel.MID: ["design", "architecture", "optimization", "mentoring", "code review"],
            ExperienceLevel.SENIOR: ["leadership", "architecture", "strategy", "complex systems", "technical decisions"],
            ExperienceLevel.LEAD: ["team management", "technical leadership", "project planning", "cross-functional"],
            ExperienceLevel.PRINCIPAL: ["technical vision", "innovation", "system architecture", "technical strategy"],
            ExperienceLevel.EXECUTIVE: ["organizational strategy", "technical vision", "business alignment", "leadership"]
        }
        
        return level_keywords.get(experience_level, [])
    
    def _calculate_importance_scores(self, 
                                   contexts: List[RetrievalContext], 
                                   profile: CandidateProfile, 
                                   category: QuestionCategory) -> List[RetrievalContext]:
        """Calculate importance scores based on profile relevance and content quality"""
        
        # Extract profile keywords for matching
        profile_keywords = set(self._extract_profile_keywords(profile))
        category_keywords = set(self.category_keywords.get(category, []))
        experience_multipliers = self.experience_multipliers.get(profile.target_role.level, {})
        
        for context in contexts:
            content_lower = context.content.lower()
            
            # Base importance score
            importance = 0.0
            
            # Profile keyword matching (40% weight)
            profile_matches = sum(1 for keyword in profile_keywords if keyword in content_lower)
            profile_score = min(profile_matches / max(len(profile_keywords), 1), 1.0) * 0.4
            importance += profile_score
            
            # Category keyword matching (30% weight)
            category_matches = sum(1 for keyword in category_keywords if keyword in content_lower)
            category_score = min(category_matches / max(len(category_keywords), 1), 1.0) * 0.3
            importance += category_score
            
            # Content quality indicators (20% weight)
            quality_score = self._assess_content_quality(context.content) * 0.2
            importance += quality_score
            
            # Experience level relevance (10% weight)
            experience_score = 0.0
            for keyword, multiplier in experience_multipliers.items():
                if keyword in content_lower:
                    experience_score += (multiplier - 1.0) * 0.1
            importance += min(experience_score, 0.1)
            
            # Normalize to [0, 1]
            context.importance_score = min(importance, 1.0)
        
        return contexts
    
    def _assess_content_quality(self, content: str) -> float:
        """Assess the quality of content for question generation"""
        if not content:
            return 0.0
        
        quality_score = 0.0
        
        # Length appropriateness (not too short, not too long)
        length = len(content)
        if 100 <= length <= 1000:
            quality_score += 0.3
        elif 50 <= length < 100 or 1000 < length <= 2000:
            quality_score += 0.2
        elif length > 2000:
            quality_score += 0.1
        
        # Sentence structure (presence of complete sentences)
        sentences = re.split(r'[.!?]+', content)
        complete_sentences = [s for s in sentences if len(s.strip()) > 10]
        if len(complete_sentences) >= 2:
            quality_score += 0.3
        elif len(complete_sentences) == 1:
            quality_score += 0.2
        
        # Technical content indicators
        technical_indicators = [
            'implemented', 'developed', 'designed', 'architected', 'optimized',
            'managed', 'led', 'created', 'built', 'deployed', 'maintained'
        ]
        technical_count = sum(1 for indicator in technical_indicators if indicator in content.lower())
        quality_score += min(technical_count * 0.1, 0.4)
        
        return min(quality_score, 1.0)
    
    def _apply_diversity_ranking(self, 
                               contexts: List[RetrievalContext], 
                               diversity_threshold: float) -> List[RetrievalContext]:
        """Apply diversity ranking to ensure varied context"""
        
        if len(contexts) <= 1:
            return contexts
        
        # Calculate pairwise similarity for diversity scoring
        for i, context in enumerate(contexts):
            diversity_scores = []
            
            for j, other_context in enumerate(contexts):
                if i != j:
                    similarity = self._calculate_text_similarity(context.content, other_context.content)
                    diversity_scores.append(1.0 - similarity)  # Diversity is inverse of similarity
            
            # Average diversity score
            context.diversity_score = sum(diversity_scores) / len(diversity_scores) if diversity_scores else 1.0
        
        # Filter out contexts that are too similar to higher-ranked ones
        filtered_contexts = []
        for context in sorted(contexts, key=lambda x: x.relevance_score, reverse=True):
            is_diverse = True
            
            for existing_context in filtered_contexts:
                similarity = self._calculate_text_similarity(context.content, existing_context.content)
                if similarity > diversity_threshold:
                    is_diverse = False
                    break
            
            if is_diverse:
                filtered_contexts.append(context)
        
        return filtered_contexts
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text chunks using simple word overlap"""
        if not text1 or not text2:
            return 0.0
        
        # Tokenize and normalize
        words1 = set(re.findall(r'\b\w+\b', text1.lower()))
        words2 = set(re.findall(r'\b\w+\b', text2.lower()))
        
        if not words1 or not words2:
            return 0.0
        
        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_final_scores(self, 
                              contexts: List[RetrievalContext], 
                              profile: CandidateProfile, 
                              category: QuestionCategory) -> List[RetrievalContext]:
        """Calculate final scores combining relevance, importance, and diversity"""
        
        # Weights for different score components
        relevance_weight = 0.4
        importance_weight = 0.4
        diversity_weight = 0.2
        
        for context in contexts:
            # Combine scores with weights
            final_score = (
                context.relevance_score * relevance_weight +
                context.importance_score * importance_weight +
                context.diversity_score * diversity_weight
            )
            
            # Apply experience level boost for highly relevant content
            if context.importance_score > 0.7:
                experience_boost = self._get_experience_boost(context.content, profile.target_role.level)
                final_score *= (1.0 + experience_boost)
            
            context.final_score = min(final_score, 1.0)
        
        return contexts
    
    def _get_experience_boost(self, content: str, experience_level: ExperienceLevel) -> float:
        """Get experience-based boost for content scoring"""
        content_lower = content.lower()
        
        # Experience-specific boost keywords
        boost_keywords = self.experience_multipliers.get(experience_level, {})
        
        boost = 0.0
        for keyword, multiplier in boost_keywords.items():
            if keyword in content_lower:
                boost += (multiplier - 1.0) * 0.1
        
        return min(boost, 0.3)  # Cap boost at 30%
    
    def get_context_summary(self, contexts: List[RetrievalContext]) -> Dict[str, Any]:
        """Generate a summary of retrieved contexts for analysis"""
        if not contexts:
            return {
                "total_contexts": 0,
                "average_relevance": 0.0,
                "average_importance": 0.0,
                "average_diversity": 0.0,
                "source_documents": [],
                "content_length_stats": {}
            }
        
        # Calculate statistics
        total_contexts = len(contexts)
        avg_relevance = sum(c.relevance_score for c in contexts) / total_contexts
        avg_importance = sum(c.importance_score for c in contexts) / total_contexts
        avg_diversity = sum(c.diversity_score for c in contexts) / total_contexts
        
        # Source document distribution
        source_docs = defaultdict(int)
        for context in contexts:
            source_docs[context.source_document] += 1
        
        # Content length statistics
        lengths = [len(c.content) for c in contexts]
        length_stats = {
            "min": min(lengths),
            "max": max(lengths),
            "average": sum(lengths) / len(lengths),
            "total": sum(lengths)
        }
        
        return {
            "total_contexts": total_contexts,
            "average_relevance": round(avg_relevance, 3),
            "average_importance": round(avg_importance, 3),
            "average_diversity": round(avg_diversity, 3),
            "source_documents": dict(source_docs),
            "content_length_stats": length_stats
        }


class RAGRetrievalService:
    """
    Service wrapper for RAG retrieval functionality
    """
    
    def __init__(self, vector_db: VectorDatabase):
        self.retriever = RAGRetriever(vector_db)
    
    async def retrieve_for_question_generation(self,
                                             profile: CandidateProfile,
                                             category: QuestionCategory,
                                             difficulty: DifficultyLevel,
                                             focus_areas: Optional[List[str]] = None,
                                             max_contexts: int = 5) -> List[RetrievalContext]:
        """
        Retrieve contexts specifically for question generation
        
        Args:
            profile: Candidate profile
            category: Question category
            difficulty: Question difficulty level
            focus_areas: Optional focus areas for targeted retrieval
            max_contexts: Maximum number of contexts to retrieve
            
        Returns:
            List of relevant contexts for question generation
        """
        try:
            # Build query based on category and focus areas
            query_parts = []
            
            # Add category-specific terms
            if category in self.retriever.category_keywords:
                query_parts.extend(self.retriever.category_keywords[category][:3])
            
            # Add focus areas if provided
            if focus_areas:
                query_parts.extend(focus_areas)
            
            # Add difficulty-specific terms
            difficulty_terms = {
                DifficultyLevel.EASY: ["basic", "introduction", "fundamentals"],
                DifficultyLevel.MEDIUM: ["intermediate", "practical", "application"],
                DifficultyLevel.HARD: ["advanced", "complex", "expert", "challenging"]
            }
            query_parts.extend(difficulty_terms.get(difficulty, []))
            
            # Create query
            query = " ".join(query_parts) if query_parts else "experience skills projects"
            
            # Retrieve contexts
            contexts = self.retriever.retrieve_context(
                query=query,
                profile=profile,
                category=category,
                max_results=max_contexts,
                diversity_threshold=0.6,  # Allow some similarity for question generation
                min_relevance=0.2  # Lower threshold for more diverse content
            )
            
            logger.info(f"Retrieved {len(contexts)} contexts for {category} questions")
            return contexts
            
        except Exception as e:
            logger.error(f"Failed to retrieve contexts for question generation: {e}")
            return []
    
    def get_retrieval_stats(self) -> Dict[str, Any]:
        """Get statistics about the retrieval system"""
        return {
            "vector_db_stats": self.retriever.vector_db.get_stats(),
            "category_keywords_count": {
                category.value: len(keywords) 
                for category, keywords in self.retriever.category_keywords.items()
            },
            "experience_levels_supported": list(self.retriever.experience_multipliers.keys())
        }