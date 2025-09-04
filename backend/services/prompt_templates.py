"""
Prompt templates for question generation across different categories
"""
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

from models.question import QuestionCategory, QuestionType
from models.candidate import DifficultyLevel, ExperienceLevel

logger = logging.getLogger(__name__)


@dataclass
class PromptContext:
    """Context information for prompt generation"""
    candidate_name: str
    experience_level: ExperienceLevel
    target_role: str
    industry: str
    key_skills: List[str]
    technologies: List[str]
    previous_roles: List[str]
    companies: List[str]
    relevant_context: str  # From RAG retrieval
    focus_areas: Optional[List[str]] = None


class PromptTemplateManager:
    """Manager for question generation prompt templates"""
    
    def __init__(self):
        self.system_prompts = self._initialize_system_prompts()
        self.category_templates = self._initialize_category_templates()
        self.difficulty_modifiers = self._initialize_difficulty_modifiers()
        self.experience_modifiers = self._initialize_experience_modifiers()
    
    def _initialize_system_prompts(self) -> Dict[str, str]:
        """Initialize system prompts for different contexts"""
        return {
            "base": """You are an expert interview coach and technical recruiter with extensive experience in conducting interviews across various industries and roles. Your task is to generate high-quality, relevant interview questions based on a candidate's profile and background.

Key principles:
1. Questions should be specific to the candidate's experience and target role
2. Use the candidate's actual background to create contextual questions
3. Ensure questions are appropriate for the candidate's experience level
4. Focus on practical, real-world scenarios when possible
5. Generate questions that allow candidates to showcase their strengths
6. Include follow-up questions or areas for deeper exploration

Always provide:
- Clear, well-structured questions
- Brief rationale for why this question is relevant
- Suggested answer approach or key points to cover
- Appropriate difficulty level and time allocation""",
            
            "technical": """You are a senior technical interviewer with deep expertise in software engineering, system design, and technology leadership. You specialize in creating technical questions that assess both theoretical knowledge and practical application.

Focus on:
- Technical depth appropriate to the candidate's level
- Real-world problem-solving scenarios
- Architecture and design thinking
- Code quality and best practices
- Technology-specific knowledge based on the candidate's stack
- Scalability and performance considerations

Ensure questions test both breadth and depth of technical knowledge while being fair and achievable within interview time constraints.""",
            
            "behavioral": """You are an expert in behavioral interviewing techniques with extensive experience in assessing soft skills, leadership potential, and cultural fit. You use proven frameworks like STAR method to structure questions.

Focus on:
- Past behavior as predictor of future performance
- Leadership and teamwork scenarios
- Problem-solving and decision-making processes
- Communication and interpersonal skills
- Adaptability and learning agility
- Conflict resolution and stakeholder management

Questions should encourage specific examples and detailed storytelling that reveals the candidate's true capabilities and working style.""",
            
            "situational": """You are a strategic interviewer who specializes in hypothetical scenarios and situational judgment. You create realistic workplace situations that test critical thinking and decision-making skills.

Focus on:
- Realistic workplace scenarios relevant to the target role
- Ethical dilemmas and judgment calls
- Priority setting and resource allocation
- Crisis management and problem-solving under pressure
- Stakeholder management and communication
- Strategic thinking and long-term planning

Scenarios should be challenging but fair, allowing candidates to demonstrate their thought process and reasoning abilities."""
        }
    
    def _initialize_category_templates(self) -> Dict[QuestionCategory, str]:
        """Initialize templates for each question category"""
        return {
            QuestionCategory.TECHNICAL_KNOWLEDGE: """
Based on the candidate's background in {technologies} and experience with {key_skills}, generate a technical knowledge question that:

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Experience Level: {experience_level}
- Key Technologies: {technologies}
- Relevant Background: {relevant_context}

Requirements:
1. Test specific technical knowledge relevant to their stack
2. Include both theoretical understanding and practical application
3. Reference their actual experience when possible
4. Appropriate for {experience_level} level
5. Should take 10-15 minutes to answer thoroughly

Generate a question that allows them to demonstrate their expertise in {focus_area}.

Question should include:
- Main question with clear technical focus
- 2-3 follow-up questions for deeper exploration
- Expected answer approach
- Key technical concepts to cover
""",
            
            QuestionCategory.PROBLEM_SOLVING: """
Create a problem-solving question based on the candidate's experience at {companies} working on {relevant_context}.

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Experience Level: {experience_level}
- Previous Roles: {previous_roles}
- Relevant Experience: {relevant_context}

Requirements:
1. Present a realistic technical or business problem
2. Allow multiple solution approaches
3. Test analytical thinking and creativity
4. Include constraints and trade-offs
5. Appropriate complexity for {experience_level}
6. Should take 15-20 minutes including discussion

Focus on: {focus_area}

The problem should:
- Be relevant to their target role and industry
- Have multiple valid solutions
- Allow discussion of trade-offs and alternatives
- Test both technical and strategic thinking
""",
            
            QuestionCategory.SYSTEM_DESIGN: """
Design a system design question appropriate for a {target_role} at {experience_level} level, incorporating their experience with {technologies}.

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Experience Level: {experience_level}
- Technical Stack: {technologies}
- Relevant Background: {relevant_context}

Requirements:
1. System complexity appropriate for their level
2. Incorporate technologies they know
3. Include scalability considerations
4. Test architectural thinking
5. Allow for iterative design discussion
6. Should take 25-35 minutes

Focus Area: {focus_area}

The design question should:
- Start with clear requirements
- Allow for clarifying questions
- Test understanding of system components
- Include discussion of trade-offs
- Cover scalability and reliability
- Reference their actual experience where relevant
""",
            
            QuestionCategory.BEHAVIORAL: """
Create a behavioral question using the STAR method framework, based on the candidate's experience at {companies} in roles like {previous_roles}.

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Experience Level: {experience_level}
- Previous Companies: {companies}
- Previous Roles: {previous_roles}
- Relevant Experience: {relevant_context}

Requirements:
1. Focus on past behavior and specific examples
2. Relevant to their actual work experience
3. Test competencies important for {target_role}
4. Encourage detailed storytelling
5. Include follow-up questions for depth
6. Should take 8-12 minutes

Focus Area: {focus_area}

The question should:
- Ask for a specific situation from their background
- Test relevant soft skills and competencies
- Allow them to showcase their achievements
- Include follow-up questions about lessons learned
- Be relevant to their target role requirements
""",
            
            QuestionCategory.EXPERIENCE_BASED: """
Generate an experience-based question that explores the candidate's background at {companies} and their work with {technologies}.

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Experience Level: {experience_level}
- Key Technologies: {technologies}
- Companies: {companies}
- Relevant Projects: {relevant_context}

Requirements:
1. Deep dive into their actual experience
2. Explore specific projects or achievements
3. Test technical depth and business impact
4. Understand their role and contributions
5. Assess growth and learning
6. Should take 10-15 minutes

Focus Area: {focus_area}

The question should:
- Reference specific aspects of their background
- Explore both technical and business dimensions
- Test their understanding of impact and results
- Allow discussion of challenges and solutions
- Assess their level of ownership and leadership
""",
            
            QuestionCategory.SITUATIONAL: """
Create a situational question presenting a realistic scenario for a {target_role} in the {industry} industry.

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Experience Level: {experience_level}
- Industry: {industry}
- Background: {relevant_context}

Requirements:
1. Realistic workplace scenario for their target role
2. Test judgment and decision-making
3. Include multiple stakeholders and constraints
4. Allow for different valid approaches
5. Test communication and leadership skills
6. Should take 12-18 minutes

Focus Area: {focus_area}

The scenario should:
- Be realistic and relevant to their target role
- Include competing priorities or constraints
- Test strategic thinking and judgment
- Allow discussion of stakeholder management
- Assess communication and leadership approach
""",
            
            QuestionCategory.COMPANY_SPECIFIC: """
Generate a company-specific question that tests cultural fit and understanding of the target role at companies similar to where they want to work.

Candidate Context:
- Name: {candidate_name}
- Target Role: {target_role}
- Target Industry: {industry}
- Experience Level: {experience_level}
- Background: {relevant_context}

Requirements:
1. Test understanding of role expectations
2. Assess cultural fit and values alignment
3. Explore motivation and career goals
4. Test industry knowledge and awareness
5. Assess long-term commitment and growth
6. Should take 8-12 minutes

Focus Area: {focus_area}

The question should:
- Test understanding of the role and industry
- Explore their motivation and career goals
- Assess cultural fit and values
- Allow discussion of their unique value proposition
- Test their research and preparation
"""
        }
    
    def _initialize_difficulty_modifiers(self) -> Dict[DifficultyLevel, Dict[str, str]]:
        """Initialize difficulty level modifiers"""
        return {
            DifficultyLevel.EASY: {
                "complexity": "Keep the question straightforward with clear parameters",
                "scope": "Focus on fundamental concepts and basic application",
                "time": "Should be answerable in 8-12 minutes",
                "depth": "Test basic understanding and simple problem-solving",
                "examples": "Provide clear examples and context to guide the answer"
            },
            DifficultyLevel.MEDIUM: {
                "complexity": "Include moderate complexity with some ambiguity",
                "scope": "Test practical application and intermediate concepts",
                "time": "Should require 12-18 minutes for thorough discussion",
                "depth": "Test both breadth and some depth of knowledge",
                "examples": "Allow for multiple approaches and trade-off discussions"
            },
            DifficultyLevel.HARD: {
                "complexity": "Present complex scenarios with multiple variables",
                "scope": "Test advanced concepts and expert-level thinking",
                "time": "Should require 18-25 minutes for comprehensive coverage",
                "depth": "Test deep expertise and sophisticated problem-solving",
                "examples": "Expect nuanced understanding and innovative solutions"
            }
        }
    
    def _initialize_experience_modifiers(self) -> Dict[ExperienceLevel, Dict[str, str]]:
        """Initialize experience level modifiers"""
        return {
            ExperienceLevel.ENTRY: {
                "focus": "Fundamentals, learning ability, and potential",
                "expectations": "Basic concepts, eagerness to learn, problem-solving approach",
                "complexity": "Simple, well-defined problems with clear solutions",
                "guidance": "Provide more context and guidance in questions"
            },
            ExperienceLevel.JUNIOR: {
                "focus": "Practical application, growth mindset, collaboration",
                "expectations": "Solid fundamentals, some real-world experience, teamwork",
                "complexity": "Moderate complexity with some ambiguity",
                "guidance": "Balance independence with appropriate support"
            },
            ExperienceLevel.MID: {
                "focus": "Technical depth, leadership potential, decision-making",
                "expectations": "Strong technical skills, some mentoring, project ownership",
                "complexity": "Complex problems requiring analysis and trade-offs",
                "guidance": "Expect independent thinking with strategic awareness"
            },
            ExperienceLevel.SENIOR: {
                "focus": "Architecture, leadership, strategic thinking",
                "expectations": "Expert technical skills, team leadership, business impact",
                "complexity": "Multi-faceted problems with business implications",
                "guidance": "Expect thought leadership and innovative solutions"
            },
            ExperienceLevel.LEAD: {
                "focus": "Team leadership, technical vision, cross-functional collaboration",
                "expectations": "Technical excellence, people management, strategic planning",
                "complexity": "Organizational challenges with technical and people dimensions",
                "guidance": "Expect leadership in both technical and people aspects"
            },
            ExperienceLevel.PRINCIPAL: {
                "focus": "Technical strategy, innovation, organizational impact",
                "expectations": "Technical thought leadership, innovation, broad influence",
                "complexity": "Strategic technical challenges with long-term implications",
                "guidance": "Expect visionary thinking and transformational leadership"
            },
            ExperienceLevel.EXECUTIVE: {
                "focus": "Organizational strategy, vision, business alignment",
                "expectations": "Strategic leadership, business acumen, organizational transformation",
                "complexity": "Business-critical decisions with technical and strategic dimensions",
                "guidance": "Expect executive-level strategic thinking and leadership"
            }
        }
    
    def get_system_prompt(self, category: QuestionCategory) -> str:
        """Get appropriate system prompt for question category"""
        if category in [QuestionCategory.TECHNICAL_KNOWLEDGE, QuestionCategory.PROBLEM_SOLVING, QuestionCategory.SYSTEM_DESIGN]:
            return self.system_prompts["technical"]
        elif category == QuestionCategory.BEHAVIORAL:
            return self.system_prompts["behavioral"]
        elif category == QuestionCategory.SITUATIONAL:
            return self.system_prompts["situational"]
        else:
            return self.system_prompts["base"]
    
    def build_prompt(self, 
                    category: QuestionCategory,
                    context: PromptContext,
                    difficulty: DifficultyLevel,
                    focus_area: Optional[str] = None) -> str:
        """Build complete prompt for question generation"""
        
        # Get base template
        template = self.category_templates.get(category, "")
        if not template:
            logger.error(f"No template found for category: {category}")
            return ""
        
        # Get difficulty and experience modifiers
        difficulty_mod = self.difficulty_modifiers.get(difficulty, {})
        experience_mod = self.experience_modifiers.get(context.experience_level, {})
        
        # Prepare context variables
        context_vars = {
            "candidate_name": context.candidate_name,
            "experience_level": context.experience_level.value,
            "target_role": context.target_role,
            "industry": context.industry,
            "key_skills": ", ".join(context.key_skills[:5]),  # Limit to top 5
            "technologies": ", ".join(context.technologies[:5]),  # Limit to top 5
            "previous_roles": ", ".join(context.previous_roles[:3]),  # Limit to top 3
            "companies": ", ".join(context.companies[:3]),  # Limit to top 3
            "relevant_context": context.relevant_context[:1000],  # Limit context length
            "focus_area": focus_area or "general competency assessment"
        }
        
        # Format the template
        try:
            formatted_template = template.format(**context_vars)
        except KeyError as e:
            logger.error(f"Missing context variable in template: {e}")
            return ""
        
        # Add difficulty and experience modifiers
        modifiers = []
        
        if difficulty_mod:
            modifiers.append(f"\nDifficulty Level ({difficulty.value}):")
            for key, value in difficulty_mod.items():
                modifiers.append(f"- {key.title()}: {value}")
        
        if experience_mod:
            modifiers.append(f"\nExperience Level Considerations ({context.experience_level.value}):")
            for key, value in experience_mod.items():
                modifiers.append(f"- {key.title()}: {value}")
        
        # Add focus areas if provided
        if context.focus_areas:
            modifiers.append(f"\nAdditional Focus Areas: {', '.join(context.focus_areas)}")
        
        # Combine template with modifiers
        full_prompt = formatted_template + "\n".join(modifiers)
        
        return full_prompt
    
    def get_validation_prompt(self, question: str, context: PromptContext) -> str:
        """Generate prompt for question validation and quality scoring"""
        return f"""
Please evaluate the following interview question for quality, relevance, and appropriateness:

Question: {question}

Candidate Context:
- Target Role: {context.target_role}
- Experience Level: {context.experience_level.value}
- Key Skills: {', '.join(context.key_skills[:5])}
- Technologies: {', '.join(context.technologies[:5])}

Evaluation Criteria:
1. Relevance to candidate's background (0-10)
2. Appropriateness for experience level (0-10)
3. Clarity and specificity (0-10)
4. Potential to assess key competencies (0-10)
5. Realistic time allocation (0-10)

Please provide:
1. Overall quality score (0-100)
2. Specific feedback on strengths and weaknesses
3. Suggestions for improvement if score < 80
4. Confirmation that the question is fair and unbiased

Format your response as JSON with the following structure:
{{
    "overall_score": <0-100>,
    "dimension_scores": {{
        "relevance": <0-10>,
        "appropriateness": <0-10>,
        "clarity": <0-10>,
        "competency_assessment": <0-10>,
        "time_allocation": <0-10>
    }},
    "strengths": ["strength1", "strength2", ...],
    "weaknesses": ["weakness1", "weakness2", ...],
    "improvements": ["improvement1", "improvement2", ...],
    "is_fair_and_unbiased": <true/false>,
    "recommended_time_minutes": <5-30>
}}
"""
    
    def get_category_specific_instructions(self, category: QuestionCategory) -> str:
        """Get specific instructions for each question category"""
        instructions = {
            QuestionCategory.TECHNICAL_KNOWLEDGE: """
- Focus on specific technologies and frameworks from their background
- Include both theoretical knowledge and practical application
- Test problem-solving within their technical domain
- Allow for code examples or architectural discussions
- Include follow-up questions for depth assessment
""",
            QuestionCategory.PROBLEM_SOLVING: """
- Present realistic problems they might face in the target role
- Allow multiple solution approaches
- Test analytical thinking and creativity
- Include constraints and trade-offs
- Focus on thought process over perfect solutions
""",
            QuestionCategory.SYSTEM_DESIGN: """
- Start with clear requirements and scope
- Allow for clarifying questions
- Test understanding of scalability and reliability
- Include discussion of trade-offs and alternatives
- Appropriate complexity for their experience level
""",
            QuestionCategory.BEHAVIORAL: """
- Use STAR method framework (Situation, Task, Action, Result)
- Ask for specific examples from their background
- Focus on competencies relevant to target role
- Include follow-up questions for depth
- Test both individual and team scenarios
""",
            QuestionCategory.EXPERIENCE_BASED: """
- Deep dive into specific projects or achievements
- Explore their role and contributions
- Test technical depth and business impact
- Understand challenges faced and solutions implemented
- Assess growth and learning from experiences
""",
            QuestionCategory.SITUATIONAL: """
- Present realistic workplace scenarios
- Test judgment and decision-making
- Include multiple stakeholders and competing priorities
- Allow for different valid approaches
- Test communication and leadership skills
""",
            QuestionCategory.COMPANY_SPECIFIC: """
- Test understanding of role and industry
- Assess cultural fit and values alignment
- Explore motivation and career goals
- Test research and preparation
- Focus on their unique value proposition
"""
        }
        
        return instructions.get(category, "")


# Global prompt template manager instance
prompt_manager = PromptTemplateManager()