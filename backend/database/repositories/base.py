"""
Base repository class with common CRUD operations
"""
from typing import Generic, TypeVar, Type, List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel

from ..config import Base

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """Base repository class with common CRUD operations"""
    
    def __init__(self, model: Type[ModelType]):
        self.model = model
    
    def get(self, db: Session, id: str) -> Optional[ModelType]:
        """Get a single record by ID"""
        try:
            return db.query(self.model).filter(self.model.id == id).first()
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def get_multi(
        self, 
        db: Session, 
        skip: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ModelType]:
        """Get multiple records with pagination and filtering"""
        try:
            query = db.query(self.model)
            
            # Apply filters if provided
            if filters:
                for key, value in filters.items():
                    if hasattr(self.model, key):
                        if isinstance(value, list):
                            query = query.filter(getattr(self.model, key).in_(value))
                        else:
                            query = query.filter(getattr(self.model, key) == value)
            
            return query.offset(skip).limit(limit).all()
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def count(self, db: Session, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count records with optional filtering"""
        try:
            query = db.query(self.model)
            
            # Apply filters if provided
            if filters:
                for key, value in filters.items():
                    if hasattr(self.model, key):
                        if isinstance(value, list):
                            query = query.filter(getattr(self.model, key).in_(value))
                        else:
                            query = query.filter(getattr(self.model, key) == value)
            
            return query.count()
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def create(self, db: Session, obj_in: CreateSchemaType, **kwargs) -> ModelType:
        """Create a new record"""
        try:
            # Convert Pydantic model to dict
            if isinstance(obj_in, BaseModel):
                obj_data = obj_in.dict()
            else:
                obj_data = obj_in
            
            # Add any additional kwargs
            obj_data.update(kwargs)
            
            # Create database object
            db_obj = self.model(**obj_data)
            db.add(db_obj)
            db.commit()
            db.refresh(db_obj)
            return db_obj
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def update(
        self, 
        db: Session, 
        db_obj: ModelType, 
        obj_in: UpdateSchemaType
    ) -> ModelType:
        """Update an existing record"""
        try:
            # Convert Pydantic model to dict, excluding unset values
            if isinstance(obj_in, BaseModel):
                update_data = obj_in.dict(exclude_unset=True)
            else:
                update_data = obj_in
            
            # Update fields
            for field, value in update_data.items():
                if hasattr(db_obj, field):
                    setattr(db_obj, field, value)
            
            db.commit()
            db.refresh(db_obj)
            return db_obj
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def delete(self, db: Session, id: str) -> Optional[ModelType]:
        """Delete a record by ID"""
        try:
            db_obj = self.get(db, id)
            if db_obj:
                db.delete(db_obj)
                db.commit()
            return db_obj
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def exists(self, db: Session, id: str) -> bool:
        """Check if a record exists by ID"""
        try:
            return db.query(self.model).filter(self.model.id == id).first() is not None
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def bulk_create(self, db: Session, objs_in: List[CreateSchemaType]) -> List[ModelType]:
        """Create multiple records in bulk"""
        try:
            db_objs = []
            for obj_in in objs_in:
                if isinstance(obj_in, BaseModel):
                    obj_data = obj_in.dict()
                else:
                    obj_data = obj_in
                db_objs.append(self.model(**obj_data))
            
            db.add_all(db_objs)
            db.commit()
            
            # Refresh all objects
            for db_obj in db_objs:
                db.refresh(db_obj)
            
            return db_objs
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def bulk_update(
        self, 
        db: Session, 
        updates: List[Dict[str, Any]]
    ) -> int:
        """Bulk update records"""
        try:
            count = 0
            for update_data in updates:
                if 'id' not in update_data:
                    continue
                
                record_id = update_data.pop('id')
                result = db.query(self.model).filter(
                    self.model.id == record_id
                ).update(update_data)
                count += result
            
            db.commit()
            return count
        except SQLAlchemyError as e:
            db.rollback()
            raise e
    
    def bulk_delete(self, db: Session, ids: List[str]) -> int:
        """Delete multiple records by IDs"""
        try:
            count = db.query(self.model).filter(
                self.model.id.in_(ids)
            ).delete(synchronize_session=False)
            db.commit()
            return count
        except SQLAlchemyError as e:
            db.rollback()
            raise e