"""
Demo script for RAG retrieval system
"""
import asyncio
import json
from pathlib import Path

from services.rag_retrieval import RAGRetrievalService
from services.vector_database import VectorDatabase
from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo, 
    SkillsInfo, PreferencesInfo, ExperienceLevel, DifficultyLevel,
    TechnicalSkill, SkillLevel, WorkMode, CompanySize, InterviewType
)
from models.document import DocumentChunk, ChunkMetadata
from models.question import QuestionCategory


def create_sample_profile():
    """Create a sample candidate profile"""
    return CandidateProfile(
        id="demo_profile",
        personal_info=PersonalInfo(
            first_name="Sarah",
            last_name="Chen",
            email="sarah.chen@example.com",
            location="San Francisco, CA"
        ),
        experience=ExperienceInfo(
            total_years=8,
            current_role="Senior Full Stack Engineer",
            current_company="InnovateTech",
            previous_roles=[],
            education_level="master",
            certifications=["AWS Solutions Architect", "Google Cloud Professional"]
        ),
        target_role=TargetRoleInfo(
            title="Staff Software Engineer",
            level=ExperienceLevel.SENIOR,
            industry="Financial Technology",
            company_size=CompanySize.MEDIUM,
            work_mode=WorkMode.HYBRID
        ),
        skills=SkillsInfo(
            technical=[
                TechnicalSkill(name="Python", level=SkillLevel.EXPERT, years_of_experience=8),
                TechnicalSkill(name="React", level=SkillLevel.ADVANCED, years_of_experience=5),
                TechnicalSkill(name="PostgreSQL", level=SkillLevel.ADVANCED, years_of_experience=6),
                TechnicalSkill(name="AWS", level=SkillLevel.ADVANCED, years_of_experience=4)
            ],
            frameworks=["Django", "FastAPI", "React", "Next.js"],
            tools=["Git", "Docker", "Kubernetes", "Jenkins", "Terraform"]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL, InterviewType.BEHAVIORAL, InterviewType.SYSTEM_DESIGN],
            difficulty_level=DifficultyLevel.HARD,
            question_count=30
        )
    )


def create_sample_documents():
    """Create sample document chunks"""
    return [
        DocumentChunk(
            id="resume_chunk_1",
            content="Led the development of a high-frequency trading platform using Python and Django. Implemented real-time data processing pipelines that handle over 1 million transactions per second. Optimized database queries and introduced Redis caching, reducing latency by 60%.",
            start_index=0,
            end_index=200,
            metadata=ChunkMetadata(
                section="professional_experience",
                page_number=1,
                confidence=0.95
            )
        ),
        DocumentChunk(
            id="resume_chunk_2",
            content="Architected and deployed microservices infrastructure on AWS using Kubernetes and Docker. Designed CI/CD pipelines with Jenkins and implemented infrastructure as code with Terraform. Reduced deployment time from 2 hours to 15 minutes.",
            start_index=201,
            end_index=400,
            metadata=ChunkMetadata(
                section="technical_achievements",
                page_number=1,
                confidence=0.92
            )
        ),
        DocumentChunk(
            id="resume_chunk_3",
            content="Mentored 5 junior developers and established code review processes. Led cross-functional teams in agile development cycles. Collaborated with product managers to define technical requirements and delivered features ahead of schedule.",
            start_index=401,
            end_index=600,
            metadata=ChunkMetadata(
                section="leadership_experience",
                page_number=1,
                confidence=0.88
            )
        ),
        DocumentChunk(
            id="resume_chunk_4",
            content="Built responsive web applications using React and Next.js. Implemented state management with Redux and integrated with RESTful APIs. Focused on performance optimization and accessibility compliance (WCAG 2.1).",
            start_index=601,
            end_index=800,
            metadata=ChunkMetadata(
                section="frontend_development",
                page_number=2,
                confidence=0.90
            )
        ),
        DocumentChunk(
            id="resume_chunk_5",
            content="Designed and implemented automated testing frameworks using pytest and Jest. Achieved 95% code coverage and reduced bug reports by 70%. Established monitoring and alerting systems using Prometheus and Grafana.",
            start_index=801,
            end_index=1000,
            metadata=ChunkMetadata(
                section="quality_assurance",
                page_number=2,
                confidence=0.87
            )
        ),
        DocumentChunk(
            id="project_chunk_1",
            content="Developed a machine learning recommendation system for e-commerce platform. Used collaborative filtering and content-based algorithms to improve user engagement by 40%. Implemented A/B testing framework to measure performance improvements.",
            start_index=0,
            end_index=200,
            metadata=ChunkMetadata(
                section="ml_project",
                page_number=1,
                confidence=0.93
            )
        ),
        DocumentChunk(
            id="project_chunk_2",
            content="Created a real-time chat application with WebSocket support. Built scalable backend with Node.js and Socket.io, supporting 10,000+ concurrent users. Implemented message encryption and user authentication with JWT tokens.",
            start_index=201,
            end_index=400,
            metadata=ChunkMetadata(
                section="fullstack_project",
                page_number=1,
                confidence=0.91
            )
        )
    ]


async def demo_rag_retrieval():
    """Demonstrate RAG retrieval functionality"""
    print("🚀 RAG Retrieval System Demo")
    print("=" * 50)
    
    # Setup vector database
    print("\n📊 Setting up vector database...")
    vector_db = VectorDatabase(index_path="./demo_rag_data")
    
    # Add sample documents
    print("📄 Adding sample document chunks...")
    chunks = create_sample_documents()
    added_count = vector_db.add_chunks_batch(chunks)
    print(f"✅ Added {added_count} document chunks to vector database")
    
    # Create RAG service
    rag_service = RAGRetrievalService(vector_db)
    
    # Create sample profile
    profile = create_sample_profile()
    print(f"\n👤 Created profile for {profile.personal_info.first_name} {profile.personal_info.last_name}")
    print(f"   Target Role: {profile.target_role.title}")
    print(f"   Experience Level: {profile.target_role.level}")
    print(f"   Key Skills: {', '.join([skill.name for skill in profile.skills.technical[:3]])}")
    
    # Test different question categories
    categories_to_test = [
        (QuestionCategory.TECHNICAL_KNOWLEDGE, ["Python", "Django", "AWS"]),
        (QuestionCategory.BEHAVIORAL, ["leadership", "mentoring", "collaboration"]),
        (QuestionCategory.SYSTEM_DESIGN, ["architecture", "scalability", "microservices"]),
        (QuestionCategory.EXPERIENCE_BASED, ["projects", "achievements", "challenges"])
    ]
    
    print("\n🔍 Testing RAG retrieval for different question categories:")
    print("-" * 60)
    
    for category, focus_areas in categories_to_test:
        print(f"\n📋 Category: {category.value.upper()}")
        print(f"🎯 Focus Areas: {', '.join(focus_areas)}")
        
        # Retrieve contexts
        contexts = await rag_service.retrieve_for_question_generation(
            profile=profile,
            category=category,
            difficulty=DifficultyLevel.HARD,
            focus_areas=focus_areas,
            max_contexts=3
        )
        
        print(f"📊 Retrieved {len(contexts)} relevant contexts:")
        
        for i, context in enumerate(contexts, 1):
            print(f"\n   Context {i} (Score: {context.final_score:.3f}):")
            print(f"   📝 Content: {context.content[:100]}...")
            print(f"   🔗 Source: {context.chunk_id}")
            print(f"   📈 Relevance: {context.relevance_score:.3f}")
            print(f"   ⭐ Importance: {context.importance_score:.3f}")
            print(f"   🎨 Diversity: {context.diversity_score:.3f}")
    
    # Test query enhancement
    print(f"\n🔧 Testing Query Enhancement:")
    print("-" * 30)
    
    original_query = "software development experience"
    enhancement = rag_service.retriever.enhance_query(
        original_query, 
        profile, 
        QuestionCategory.TECHNICAL_KNOWLEDGE
    )
    
    print(f"Original Query: '{enhancement.original_query}'")
    print(f"Enhanced Query: '{enhancement.enhanced_query}'")
    print(f"Profile Keywords: {enhancement.profile_keywords[:5]}")
    print(f"Category Keywords: {enhancement.category_keywords[:3]}")
    
    # Show retrieval statistics
    print(f"\n📊 Retrieval System Statistics:")
    print("-" * 35)
    
    stats = rag_service.get_retrieval_stats()
    db_stats = stats["vector_db_stats"]
    
    print(f"Total Vectors: {db_stats['total_vectors']}")
    print(f"Vector Dimension: {db_stats['dimension']}")
    print(f"Model: {db_stats['model_name']}")
    print(f"Categories Supported: {len(stats['category_keywords_count'])}")
    print(f"Experience Levels: {len(stats['experience_levels_supported'])}")
    
    # Test context summary
    print(f"\n📋 Context Summary Example:")
    print("-" * 30)
    
    all_contexts = await rag_service.retrieve_for_question_generation(
        profile=profile,
        category=QuestionCategory.TECHNICAL_KNOWLEDGE,
        difficulty=DifficultyLevel.MEDIUM,
        max_contexts=5
    )
    
    summary = rag_service.retriever.get_context_summary(all_contexts)
    
    print(f"Total Contexts: {summary['total_contexts']}")
    print(f"Average Relevance: {summary['average_relevance']:.3f}")
    print(f"Average Importance: {summary['average_importance']:.3f}")
    print(f"Average Diversity: {summary['average_diversity']:.3f}")
    print(f"Source Documents: {summary['source_documents']}")
    print(f"Content Length Stats: {summary['content_length_stats']}")
    
    print(f"\n✅ RAG Retrieval Demo Complete!")
    print("🎯 The system successfully:")
    print("   • Enhanced queries with profile context")
    print("   • Retrieved relevant document chunks")
    print("   • Scored content by relevance and importance")
    print("   • Applied diversity ranking")
    print("   • Provided comprehensive statistics")
    
    # Cleanup
    vector_db.clear()
    print("\n🧹 Cleaned up demo data")


if __name__ == "__main__":
    asyncio.run(demo_rag_retrieval())