"""
Tests for profile management API endpoints
"""
import pytest
import json
from datetime import datetime
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from database.connection import Base, get_db
from database.orm_models import CandidateProfileORM, ProfileSessionORM
from models.candidate import (
    PersonalInfo,
    ExperienceInfo,
    TargetRoleInfo,
    SkillsInfo,
    PreferencesInfo,
    CandidateProfileCreate,
    EducationLevel,
    ExperienceLevel,
    CompanySize,
    WorkMode,
    DifficultyLevel,
    InterviewType
)

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def db_session():
    """Create test database session"""
    Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)


@pytest.fixture
def sample_profile_data():
    """Sample profile data for testing"""
    return {
        "personal_info": {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "phone": "+1234567890",
            "location": "San Francisco, CA",
            "linkedin_url": "https://linkedin.com/in/johndoe",
            "github_url": "https://github.com/johndoe"
        },
        "experience": {
            "total_years": 5,
            "current_role": "Senior Software Engineer",
            "current_company": "Tech Corp",
            "previous_roles": [
                {
                    "title": "Software Engineer",
                    "company": "StartupCo",
                    "duration": "2 years",
                    "description": "Full-stack development",
                    "technologies": ["Python", "React", "PostgreSQL"]
                }
            ],
            "education_level": "bachelor",
            "certifications": ["AWS Certified Developer"]
        },
        "target_role": {
            "title": "Staff Software Engineer",
            "level": "senior",
            "industry": "Technology",
            "company_size": "large",
            "work_mode": "hybrid",
            "expected_salary": {
                "min": 150000,
                "max": 200000,
                "currency": "USD"
            }
        },
        "skills": {
            "technical": [
                {
                    "name": "Python",
                    "level": "advanced",
                    "years_of_experience": 5
                },
                {
                    "name": "React",
                    "level": "intermediate",
                    "years_of_experience": 3
                }
            ],
            "soft": ["Leadership", "Communication", "Problem Solving"],
            "languages": [
                {
                    "name": "English",
                    "proficiency": "native"
                },
                {
                    "name": "Spanish",
                    "proficiency": "conversational"
                }
            ],
            "frameworks": ["Django", "FastAPI", "React"],
            "tools": ["Docker", "Kubernetes", "Git"]
        },
        "preferences": {
            "interview_types": ["technical", "behavioral", "system_design"],
            "focus_areas": ["Backend Development", "System Architecture"],
            "difficulty_level": "medium",
            "question_count": 25,
            "time_allocation": 120
        }
    }


class TestProfileCreation:
    """Test profile creation endpoints"""
    
    def test_create_profile_assessment_success(self, client, sample_profile_data, db_session):
        """Test successful profile creation"""
        response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "data" in data
        assert "message" in data
        
        profile_data = data["data"]
        assert "id" in profile_data
        assert profile_data["personal_info"]["first_name"] == "John"
        assert profile_data["personal_info"]["last_name"] == "Doe"
        assert profile_data["experience"]["total_years"] == 5
        assert profile_data["target_role"]["title"] == "Staff Software Engineer"
        assert len(profile_data["skills"]["technical"]) == 2
        assert len(profile_data["preferences"]["interview_types"]) == 3
    
    def test_create_profile_assessment_validation_error(self, client, db_session):
        """Test profile creation with validation errors"""
        invalid_data = {
            "personal_info": {
                "first_name": "",  # Invalid: empty name
                "last_name": "Doe",
                "email": "invalid-email"  # Invalid: bad email format
            }
        }
        
        response = client.post("/api/v1/profiles/assessment", json=invalid_data)
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        assert "validation_errors" in data
    
    def test_create_profile_assessment_missing_fields(self, client, db_session):
        """Test profile creation with missing required fields"""
        incomplete_data = {
            "personal_info": {
                "first_name": "John",
                "last_name": "Doe",
                "email": "john@example.com"
            }
            # Missing other required sections
        }
        
        response = client.post("/api/v1/profiles/assessment", json=incomplete_data)
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False


class TestProfileRetrieval:
    """Test profile retrieval endpoints"""
    
    def test_get_profile_success(self, client, sample_profile_data, db_session):
        """Test successful profile retrieval"""
        # First create a profile
        create_response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        assert create_response.status_code == 200
        
        profile_id = create_response.json()["data"]["id"]
        
        # Then retrieve it
        response = client.get(f"/api/v1/profiles/{profile_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        profile_data = data["data"]
        assert profile_data["id"] == profile_id
        assert profile_data["personal_info"]["first_name"] == "John"
    
    def test_get_profile_not_found(self, client, db_session):
        """Test retrieving non-existent profile"""
        response = client.get("/api/v1/profiles/nonexistent-id")
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()
    
    def test_list_profiles_empty(self, client, db_session):
        """Test listing profiles when none exist"""
        response = client.get("/api/v1/profiles/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["data"] == []
    
    def test_list_profiles_with_data(self, client, sample_profile_data, db_session):
        """Test listing profiles with existing data"""
        # Create a few profiles
        for i in range(3):
            profile_data = sample_profile_data.copy()
            profile_data["personal_info"]["first_name"] = f"User{i}"
            client.post("/api/v1/profiles/assessment", json=profile_data)
        
        # List profiles
        response = client.get("/api/v1/profiles/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert len(data["data"]) == 3
    
    def test_list_profiles_pagination(self, client, sample_profile_data, db_session):
        """Test profile listing with pagination"""
        # Create multiple profiles
        for i in range(5):
            profile_data = sample_profile_data.copy()
            profile_data["personal_info"]["first_name"] = f"User{i}"
            client.post("/api/v1/profiles/assessment", json=profile_data)
        
        # Test pagination
        response = client.get("/api/v1/profiles/?skip=2&limit=2")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert len(data["data"]) == 2


class TestProfileUpdate:
    """Test profile update endpoints"""
    
    def test_update_profile_success(self, client, sample_profile_data, db_session):
        """Test successful profile update"""
        # Create a profile
        create_response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        profile_id = create_response.json()["data"]["id"]
        
        # Update profile
        update_data = {
            "personal_info": {
                "first_name": "Jane",
                "last_name": "Smith",
                "email": "jane.smith@example.com",
                "phone": "+1987654321",
                "location": "New York, NY"
            }
        }
        
        response = client.put(f"/api/v1/profiles/{profile_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        profile_data = data["data"]
        assert profile_data["personal_info"]["first_name"] == "Jane"
        assert profile_data["personal_info"]["last_name"] == "Smith"
        # Other fields should remain unchanged
        assert profile_data["experience"]["total_years"] == 5
    
    def test_update_profile_partial(self, client, sample_profile_data, db_session):
        """Test partial profile update"""
        # Create a profile
        create_response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        profile_id = create_response.json()["data"]["id"]
        
        # Update only target role
        update_data = {
            "target_role": {
                "title": "Principal Engineer",
                "level": "principal",
                "industry": "FinTech",
                "company_size": "medium",
                "work_mode": "remote"
            }
        }
        
        response = client.put(f"/api/v1/profiles/{profile_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        profile_data = data["data"]
        assert profile_data["target_role"]["title"] == "Principal Engineer"
        assert profile_data["target_role"]["level"] == "principal"
        # Other sections should remain unchanged
        assert profile_data["personal_info"]["first_name"] == "John"
    
    def test_update_profile_not_found(self, client, db_session):
        """Test updating non-existent profile"""
        update_data = {
            "personal_info": {
                "first_name": "Jane",
                "last_name": "Smith",
                "email": "jane@example.com"
            }
        }
        
        response = client.put("/api/v1/profiles/nonexistent-id", json=update_data)
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False


class TestProfileDeletion:
    """Test profile deletion endpoints"""
    
    def test_delete_profile_success(self, client, sample_profile_data, db_session):
        """Test successful profile deletion"""
        # Create a profile
        create_response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        profile_id = create_response.json()["data"]["id"]
        
        # Delete profile
        response = client.delete(f"/api/v1/profiles/{profile_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "deleted successfully" in data["message"]
        
        # Verify profile is deleted
        get_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert get_response.status_code == 404
    
    def test_delete_profile_not_found(self, client, db_session):
        """Test deleting non-existent profile"""
        response = client.delete("/api/v1/profiles/nonexistent-id")
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False


class TestSessionManagement:
    """Test session management endpoints"""
    
    def test_create_session_success(self, client, db_session):
        """Test successful session creation"""
        session_data = {
            "step": 1,
            "personal_info": {
                "first_name": "John",
                "last_name": "Doe"
            }
        }
        
        response = client.post("/api/v1/profiles/sessions", json=session_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        session_info = data["data"]
        assert "id" in session_info
        assert session_info["data"]["step"] == 1
        assert session_info["data"]["personal_info"]["first_name"] == "John"
    
    def test_get_session_success(self, client, db_session):
        """Test successful session retrieval"""
        # Create session
        session_data = {"step": 2, "data": "test"}
        create_response = client.post("/api/v1/profiles/sessions", json=session_data)
        session_id = create_response.json()["data"]["id"]
        
        # Get session
        response = client.get(f"/api/v1/profiles/sessions/{session_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        session_info = data["data"]
        assert session_info["id"] == session_id
        assert session_info["data"]["step"] == 2
    
    def test_update_session_success(self, client, db_session):
        """Test successful session update"""
        # Create session
        initial_data = {"step": 1}
        create_response = client.post("/api/v1/profiles/sessions", json=initial_data)
        session_id = create_response.json()["data"]["id"]
        
        # Update session
        updated_data = {"step": 2, "personal_info": {"first_name": "Jane"}}
        response = client.put(f"/api/v1/profiles/sessions/{session_id}", json=updated_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        session_info = data["data"]
        assert session_info["data"]["step"] == 2
        assert session_info["data"]["personal_info"]["first_name"] == "Jane"
    
    def test_delete_session_success(self, client, db_session):
        """Test successful session deletion"""
        # Create session
        session_data = {"step": 1}
        create_response = client.post("/api/v1/profiles/sessions", json=session_data)
        session_id = create_response.json()["data"]["id"]
        
        # Delete session
        response = client.delete(f"/api/v1/profiles/sessions/{session_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        
        # Verify session is deleted
        get_response = client.get(f"/api/v1/profiles/sessions/{session_id}")
        assert get_response.status_code == 404
    
    def test_session_not_found(self, client, db_session):
        """Test accessing non-existent session"""
        response = client.get("/api/v1/profiles/sessions/nonexistent-id")
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False


class TestProfileValidation:
    """Test profile data validation"""
    
    def test_invalid_email_format(self, client, sample_profile_data, db_session):
        """Test validation of invalid email format"""
        sample_profile_data["personal_info"]["email"] = "invalid-email"
        
        response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        assert "validation_errors" in data
    
    def test_invalid_phone_format(self, client, sample_profile_data, db_session):
        """Test validation of invalid phone format"""
        sample_profile_data["personal_info"]["phone"] = "123"  # Too short
        
        response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
    
    def test_invalid_salary_range(self, client, sample_profile_data, db_session):
        """Test validation of invalid salary range"""
        sample_profile_data["target_role"]["expected_salary"]["min"] = 200000
        sample_profile_data["target_role"]["expected_salary"]["max"] = 150000  # Max < Min
        
        response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
    
    def test_invalid_enum_values(self, client, sample_profile_data, db_session):
        """Test validation of invalid enum values"""
        sample_profile_data["experience"]["education_level"] = "invalid_level"
        
        response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False


@pytest.mark.integration
class TestProfileIntegration:
    """Integration tests for profile workflows"""
    
    def test_complete_profile_workflow(self, client, sample_profile_data, db_session):
        """Test complete profile creation, retrieval, update, and deletion workflow"""
        # 1. Create profile
        create_response = client.post("/api/v1/profiles/assessment", json=sample_profile_data)
        assert create_response.status_code == 200
        profile_id = create_response.json()["data"]["id"]
        
        # 2. Retrieve profile
        get_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert get_response.status_code == 200
        assert get_response.json()["data"]["id"] == profile_id
        
        # 3. Update profile
        update_data = {"personal_info": {"first_name": "Updated"}}
        update_response = client.put(f"/api/v1/profiles/{profile_id}", json=update_data)
        assert update_response.status_code == 200
        assert update_response.json()["data"]["personal_info"]["first_name"] == "Updated"
        
        # 4. Delete profile
        delete_response = client.delete(f"/api/v1/profiles/{profile_id}")
        assert delete_response.status_code == 200
        
        # 5. Verify deletion
        final_get_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert final_get_response.status_code == 404
    
    def test_session_workflow(self, client, db_session):
        """Test complete session management workflow"""
        # 1. Create session
        initial_data = {"step": 1, "personal_info": {"first_name": "John"}}
        create_response = client.post("/api/v1/profiles/sessions", json=initial_data)
        assert create_response.status_code == 200
        session_id = create_response.json()["data"]["id"]
        
        # 2. Update session multiple times (simulating form progress)
        for step in range(2, 5):
            update_data = {"step": step, "additional_data": f"step_{step}"}
            update_response = client.put(f"/api/v1/profiles/sessions/{session_id}", json=update_data)
            assert update_response.status_code == 200
            assert update_response.json()["data"]["data"]["step"] == step
        
        # 3. Retrieve final session
        get_response = client.get(f"/api/v1/profiles/sessions/{session_id}")
        assert get_response.status_code == 200
        assert get_response.json()["data"]["data"]["step"] == 4
        
        # 4. Clean up session
        delete_response = client.delete(f"/api/v1/profiles/sessions/{session_id}")
        assert delete_response.status_code == 200