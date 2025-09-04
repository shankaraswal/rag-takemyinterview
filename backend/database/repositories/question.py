"""
Repository for question and question set operations
"""
import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func

from .base import BaseRepository
from ..orm_models import QuestionSetORM, QuestionORM
from models.question import (
    QuestionGenerationRequest, QuestionCreate, QuestionUpdate,
    QuestionCategory, QuestionType, DifficultyLevel
)


class QuestionSetRepository(BaseRepository[QuestionSetORM, Dict[str, Any], Dict[str, Any]]):
    """Repository for question set operations"""
    
    def __init__(self):
        super().__init__(QuestionSetORM)
    
    def create_question_set(
        self, 
        db: Session, 
        profile_id: str, 
        metadata: Dict[str, Any]
    ) -> QuestionSetORM:
        """Create a new question set"""
        try:
            question_set_id = str(uuid.uuid4())
            question_set_data = {
                'id': question_set_id,
                'profile_id': profile_id,
                'metadata': metadata
            }
            
            question_set = QuestionSetORM(**question_set_data)
            db.add(question_set)
            db.commit()
            db.refresh(question_set)
            return question_set
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_profile(self, db: Session, profile_id: str, skip: int = 0, limit: int = 100) -> List[QuestionSetORM]:
        """Get all question sets for a profile"""
        try:
            return db.query(self.model).filter(
                self.model.profile_id == profile_id
            ).order_by(desc(self.model.created_at)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_latest_by_profile(self, db: Session, profile_id: str) -> Optional[QuestionSetORM]:
        """Get the most recent question set for a profile"""
        try:
            return db.query(self.model).filter(
                self.model.profile_id == profile_id
            ).order_by(desc(self.model.created_at)).first()
        except Exception as e:
            db.rollback()
            raise e
    
    def update_metadata(self, db: Session, question_set_id: str, metadata: Dict[str, Any]) -> Optional[QuestionSetORM]:
        """Update question set metadata"""
        try:
            question_set = self.get(db, question_set_id)
            if question_set:
                question_set.metadata = metadata
                db.commit()
                db.refresh(question_set)
            return question_set
        except Exception as e:
            db.rollback()
            raise e
    
    def get_statistics(self, db: Session) -> Dict[str, Any]:
        """Get question set statistics"""
        try:
            total_sets = db.query(self.model).count()
            
            # Average questions per set
            avg_questions = db.query(
                func.avg(func.json_extract(self.model.metadata, '$.total_questions'))
            ).scalar()
            
            # Most recent sets
            recent_sets = db.query(self.model).order_by(
                desc(self.model.created_at)
            ).limit(5).all()
            
            return {
                'total_question_sets': total_sets,
                'average_questions_per_set': avg_questions or 0,
                'recent_sets_count': len(recent_sets)
            }
        except Exception as e:
            db.rollback()
            raise e


class QuestionRepository(BaseRepository[QuestionORM, QuestionCreate, QuestionUpdate]):
    """Repository for question operations"""
    
    def __init__(self):
        super().__init__(QuestionORM)
    
    def create_question(
        self, 
        db: Session, 
        question_set_id: str, 
        obj_in: QuestionCreate
    ) -> QuestionORM:
        """Create a new question"""
        try:
            question_id = str(uuid.uuid4())
            question_data = obj_in.dict()
            question_data['id'] = question_id
            question_data['question_set_id'] = question_set_id
            
            question = QuestionORM(**question_data)
            db.add(question)
            db.commit()
            db.refresh(question)
            return question
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_question_set(self, db: Session, question_set_id: str) -> List[QuestionORM]:
        """Get all questions for a question set"""
        try:
            return db.query(self.model).filter(
                self.model.question_set_id == question_set_id
            ).order_by(self.model.generated_at).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_category(
        self, 
        db: Session, 
        category: QuestionCategory, 
        question_set_id: Optional[str] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[QuestionORM]:
        """Get questions by category"""
        try:
            query = db.query(self.model).filter(self.model.category == category)
            
            if question_set_id:
                query = query.filter(self.model.question_set_id == question_set_id)
            
            return query.order_by(desc(self.model.relevance_score)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_difficulty(
        self, 
        db: Session, 
        difficulty: DifficultyLevel,
        question_set_id: Optional[str] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[QuestionORM]:
        """Get questions by difficulty"""
        try:
            query = db.query(self.model).filter(self.model.difficulty == difficulty)
            
            if question_set_id:
                query = query.filter(self.model.question_set_id == question_set_id)
            
            return query.order_by(desc(self.model.relevance_score)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def search_questions(
        self,
        db: Session,
        search_query: Optional[str] = None,
        categories: Optional[List[QuestionCategory]] = None,
        types: Optional[List[QuestionType]] = None,
        difficulties: Optional[List[DifficultyLevel]] = None,
        tags: Optional[List[str]] = None,
        min_relevance_score: Optional[float] = None,
        question_set_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[QuestionORM]:
        """Search questions with various filters"""
        try:
            query = db.query(self.model)
            
            # Filter by question set
            if question_set_id:
                query = query.filter(self.model.question_set_id == question_set_id)
            
            # Text search in content, context, or rationale
            if search_query:
                search_filter = or_(
                    self.model.content.ilike(f"%{search_query}%"),
                    self.model.context.ilike(f"%{search_query}%"),
                    self.model.rationale.ilike(f"%{search_query}%")
                )
                query = query.filter(search_filter)
            
            # Filter by categories
            if categories:
                query = query.filter(self.model.category.in_(categories))
            
            # Filter by types
            if types:
                query = query.filter(self.model.type.in_(types))
            
            # Filter by difficulties
            if difficulties:
                query = query.filter(self.model.difficulty.in_(difficulties))
            
            # Filter by minimum relevance score
            if min_relevance_score is not None:
                query = query.filter(self.model.relevance_score >= min_relevance_score)
            
            # Filter by tags (simplified - checks if any tag is in the JSON array)
            if tags:
                tag_filters = []
                for tag in tags:
                    tag_filters.append(
                        func.json_extract(self.model.tags, '$').like(f'%"{tag}"%')
                    )
                if tag_filters:
                    query = query.filter(or_(*tag_filters))
            
            return query.order_by(desc(self.model.relevance_score)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_random_questions(
        self,
        db: Session,
        count: int,
        categories: Optional[List[QuestionCategory]] = None,
        difficulties: Optional[List[DifficultyLevel]] = None,
        question_set_id: Optional[str] = None
    ) -> List[QuestionORM]:
        """Get random questions with optional filters"""
        try:
            query = db.query(self.model)
            
            if question_set_id:
                query = query.filter(self.model.question_set_id == question_set_id)
            
            if categories:
                query = query.filter(self.model.category.in_(categories))
            
            if difficulties:
                query = query.filter(self.model.difficulty.in_(difficulties))
            
            # Use database-specific random function
            return query.order_by(func.random()).limit(count).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def update_relevance_score(self, db: Session, question_id: str, score: float) -> Optional[QuestionORM]:
        """Update question relevance score"""
        try:
            question = self.get(db, question_id)
            if question:
                question.relevance_score = score
                db.commit()
                db.refresh(question)
            return question
        except Exception as e:
            db.rollback()
            raise e
    
    def add_tags(self, db: Session, question_id: str, new_tags: List[str]) -> Optional[QuestionORM]:
        """Add tags to a question"""
        try:
            question = self.get(db, question_id)
            if question:
                existing_tags = question.tags or []
                updated_tags = list(set(existing_tags + new_tags))  # Remove duplicates
                question.tags = updated_tags
                db.commit()
                db.refresh(question)
            return question
        except Exception as e:
            db.rollback()
            raise e
    
    def get_statistics(self, db: Session, question_set_id: Optional[str] = None) -> Dict[str, Any]:
        """Get question statistics"""
        try:
            query = db.query(self.model)
            if question_set_id:
                query = query.filter(self.model.question_set_id == question_set_id)
            
            total_questions = query.count()
            
            # Count by category
            category_counts = query.with_entities(
                self.model.category,
                func.count(self.model.id)
            ).group_by(self.model.category).all()
            
            # Count by difficulty
            difficulty_counts = query.with_entities(
                self.model.difficulty,
                func.count(self.model.id)
            ).group_by(self.model.difficulty).all()
            
            # Count by type
            type_counts = query.with_entities(
                self.model.type,
                func.count(self.model.id)
            ).group_by(self.model.type).all()
            
            # Average relevance score
            avg_relevance = query.with_entities(
                func.avg(self.model.relevance_score)
            ).scalar()
            
            return {
                'total_questions': total_questions,
                'by_category': {cat.value: count for cat, count in category_counts},
                'by_difficulty': {diff.value: count for diff, count in difficulty_counts},
                'by_type': {qtype.value: count for qtype, count in type_counts},
                'average_relevance_score': avg_relevance or 0
            }
        except Exception as e:
            db.rollback()
            raise e
    
    def bulk_create_questions(
        self, 
        db: Session, 
        question_set_id: str, 
        questions: List[QuestionCreate]
    ) -> List[QuestionORM]:
        """Create multiple questions in bulk"""
        try:
            db_questions = []
            for question_data in questions:
                question_id = str(uuid.uuid4())
                question_dict = question_data.dict()
                question_dict['id'] = question_id
                question_dict['question_set_id'] = question_set_id
                
                db_questions.append(QuestionORM(**question_dict))
            
            db.add_all(db_questions)
            db.commit()
            
            # Refresh all questions
            for question in db_questions:
                db.refresh(question)
            
            return db_questions
        except Exception as e:
            db.rollback()
            raise e


# Create repository instances
question_set_repository = QuestionSetRepository()
question_repository = QuestionRepository()