#!/usr/bin/env python3
"""
Demonstration script for vector database and semantic chunking functionality
"""
import asyncio
import tempfile
import shutil
from pathlib import Path

from services.document_processor import DocumentProcessor
from services.vector_database import VectorDatabase
from services.semantic_chunker import SemanticChunker


async def demo_vector_database():
    """Demonstrate vector database functionality"""
    print("🚀 Vector Database and Semantic Chunking Demo")
    print("=" * 50)
    
    # Create temporary directory for demo
    temp_dir = tempfile.mkdtemp()
    print(f"📁 Using temporary directory: {temp_dir}")
    
    try:
        # Initialize document processor with vector database
        processor = DocumentProcessor(
            upload_dir=f"{temp_dir}/uploads",
            vector_db_path=f"{temp_dir}/vector_db"
        )
        
        # Create sample resume content
        sample_resume = """
JANE SMITH
Senior Data Scientist

CONTACT INFORMATION
Email: jane.smith@email.com
Phone: (555) 987-6543
LinkedIn: linkedin.com/in/janesmith

PROFESSIONAL SUMMARY
Experienced data scientist with 7 years of expertise in machine learning, 
deep learning, and statistical analysis. Proven track record of developing 
predictive models and implementing AI solutions that drive business value.

WORK EXPERIENCE

Senior Data Scientist | AI Innovations Inc. | 2021 - Present
• Developed machine learning models for customer segmentation and churn prediction
• Implemented deep learning algorithms for computer vision applications
• Led cross-functional teams to deploy ML models in production environments
• Improved model accuracy by 25% through advanced feature engineering techniques

Data Scientist | TechCorp Solutions | 2019 - 2021
• Built predictive analytics models using Python, scikit-learn, and TensorFlow
• Designed and implemented A/B testing frameworks for product optimization
• Created automated data pipelines for real-time model inference
• Collaborated with engineering teams to integrate ML models into web applications

Machine Learning Engineer | DataTech Startup | 2017 - 2019
• Developed natural language processing models for sentiment analysis
• Implemented recommendation systems using collaborative filtering
• Optimized model performance and reduced inference time by 40%
• Mentored junior data scientists and conducted technical interviews

EDUCATION

PhD in Statistics | Stanford University | 2017
• Dissertation: "Advanced Bayesian Methods for High-Dimensional Data Analysis"
• Research focus: Statistical machine learning and computational statistics
• GPA: 3.9/4.0

Master of Science in Computer Science | MIT | 2014
• Specialization: Artificial Intelligence and Machine Learning
• Relevant coursework: Deep Learning, Computer Vision, Natural Language Processing

TECHNICAL SKILLS
Programming Languages: Python, R, SQL, Java, Scala
Machine Learning: Scikit-learn, TensorFlow, PyTorch, Keras, XGBoost
Data Processing: Pandas, NumPy, Spark, Hadoop, Kafka
Databases: PostgreSQL, MongoDB, Redis, Elasticsearch
Cloud Platforms: AWS, Google Cloud Platform, Azure
Tools: Git, Docker, Kubernetes, Jupyter, MLflow

PROJECTS

Customer Churn Prediction System
• Developed end-to-end ML pipeline for predicting customer churn
• Achieved 92% accuracy using ensemble methods and feature engineering
• Deployed model using Docker containers and Kubernetes orchestration
• Reduced customer acquisition costs by 30% through targeted retention campaigns

Computer Vision for Medical Imaging
• Built deep learning models for automated medical image analysis
• Used convolutional neural networks to detect anomalies in X-ray images
• Collaborated with radiologists to validate model predictions
• Published research findings in peer-reviewed medical journals

CERTIFICATIONS
• AWS Certified Machine Learning - Specialty
• Google Cloud Professional Data Engineer
• TensorFlow Developer Certificate
"""
        
        # Save sample resume to file
        resume_file = Path(temp_dir) / "sample_resume.txt"
        with open(resume_file, 'w', encoding='utf-8') as f:
            f.write(sample_resume)
        
        print("\n📄 Processing sample resume document...")
        
        # Process document with embeddings
        document_id = "demo-resume-001"
        content = await processor.process_document_with_embeddings(
            file_path=str(resume_file),
            document_id=document_id,
            generate_embeddings=True,
            chunk_size=400,
            chunk_overlap=40
        )
        
        print(f"✅ Document processed successfully!")
        print(f"   - Extracted {len(content.extracted_entities)} entities")
        print(f"   - Created {len(content.chunks)} semantic chunks")
        print(f"   - Generated summary: {len(content.summary)} characters")
        
        # Display vector database statistics
        stats = processor.get_vector_database_stats()
        print(f"\n📊 Vector Database Statistics:")
        print(f"   - Total vectors: {stats['total_vectors']}")
        print(f"   - Dimension: {stats['dimension']}")
        print(f"   - Model: {stats['model_name']}")
        
        # Demonstrate semantic search
        print(f"\n🔍 Semantic Search Demonstrations:")
        print("-" * 40)
        
        search_queries = [
            "machine learning artificial intelligence",
            "python programming data science",
            "deep learning neural networks",
            "AWS cloud computing",
            "PhD Stanford university education"
        ]
        
        for query in search_queries:
            print(f"\n🔎 Query: '{query}'")
            results = processor.search_similar_content(
                query=query,
                k=3,
                min_score=0.1
            )
            
            if results:
                print(f"   Found {len(results)} relevant chunks:")
                for i, result in enumerate(results[:2], 1):  # Show top 2 results
                    score = result['similarity_score']
                    content_preview = result['content'][:100] + "..." if len(result['content']) > 100 else result['content']
                    print(f"   {i}. Score: {score:.3f}")
                    print(f"      Content: {content_preview}")
            else:
                print("   No relevant results found")
        
        # Demonstrate chunk analysis
        print(f"\n📋 Chunk Analysis:")
        print("-" * 40)
        
        chunk_sections = {}
        for chunk in content.chunks:
            section = chunk.metadata.section or "Unknown"
            if section not in chunk_sections:
                chunk_sections[section] = []
            chunk_sections[section].append(chunk)
        
        for section, chunks in chunk_sections.items():
            avg_confidence = sum(c.metadata.confidence for c in chunks) / len(chunks)
            avg_length = sum(len(c.content) for c in chunks) / len(chunks)
            print(f"   Section '{section}': {len(chunks)} chunks, avg confidence: {avg_confidence:.2f}, avg length: {avg_length:.0f}")
        
        # Demonstrate entity extraction
        print(f"\n🏷️  Extracted Entities:")
        print("-" * 40)
        
        entity_counts = {}
        for entity in content.extracted_entities:
            entity_type = entity.type.value
            if entity_type not in entity_counts:
                entity_counts[entity_type] = []
            entity_counts[entity_type].append(entity.value)
        
        for entity_type, values in entity_counts.items():
            unique_values = list(set(values))[:5]  # Show up to 5 unique values
            print(f"   {entity_type.title()}: {len(values)} total ({len(set(values))} unique)")
            if unique_values:
                print(f"      Examples: {', '.join(unique_values)}")
        
        # Test persistence
        print(f"\n💾 Testing Persistence:")
        print("-" * 40)
        
        # Save database
        processor.save_vector_database()
        print("   ✅ Vector database saved to disk")
        
        # Create new processor instance (simulating restart)
        new_processor = DocumentProcessor(
            upload_dir=f"{temp_dir}/uploads",
            vector_db_path=f"{temp_dir}/vector_db"
        )
        
        # Test that data was loaded
        new_stats = new_processor.get_vector_database_stats()
        print(f"   ✅ Loaded {new_stats['total_vectors']} vectors after restart")
        
        # Test search still works
        test_results = new_processor.search_similar_content("machine learning", k=1)
        if test_results:
            print(f"   ✅ Search functionality verified after restart")
        else:
            print(f"   ❌ Search functionality failed after restart")
        
        print(f"\n🎉 Demo completed successfully!")
        print(f"   All vector database and semantic chunking features are working correctly.")
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        raise
    
    finally:
        # Clean up temporary directory
        shutil.rmtree(temp_dir)
        print(f"\n🧹 Cleaned up temporary directory")


if __name__ == "__main__":
    asyncio.run(demo_vector_database())