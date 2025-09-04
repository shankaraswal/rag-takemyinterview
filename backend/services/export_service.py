"""
Export service for generating PDF, Word, and JSON exports of questionnaires
"""
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
from io import BytesIO
import tempfile

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

from models.question import QuestionSet, Question, QuestionCategory
from models.candidate import CandidateProfile

logger = logging.getLogger(__name__)


class ExportService:
    """Service for exporting questionnaires in various formats"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom styles for PDF generation"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#1f2937')
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceBefore=20,
            spaceAfter=12,
            textColor=colors.HexColor('#374151'),
            borderWidth=1,
            borderColor=colors.HexColor('#e5e7eb'),
            borderPadding=8
        ))
        
        # Question style
        self.styles.add(ParagraphStyle(
            name='Question',
            parent=self.styles['Normal'],
            fontSize=12,
            spaceBefore=10,
            spaceAfter=8,
            leftIndent=20,
            fontName='Helvetica-Bold'
        ))
        
        # Answer style
        self.styles.add(ParagraphStyle(
            name='Answer',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceBefore=5,
            spaceAfter=15,
            leftIndent=40,
            textColor=colors.HexColor('#6b7280')
        ))

    async def export_to_pdf(
        self, 
        question_set: QuestionSet, 
        profile: CandidateProfile,
        include_answers: bool = False,
        include_rationale: bool = True
    ) -> BytesIO:
        """
        Export questionnaire to PDF format
        
        Args:
            question_set: The question set to export
            profile: Candidate profile information
            include_answers: Whether to include suggested answers
            include_rationale: Whether to include question rationale
            
        Returns:
            BytesIO: PDF file content
        """
        try:
            logger.info(f"Generating PDF export for question set {question_set.id}")
            
            buffer = BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            story = []
            
            # Title page
            story.extend(self._create_pdf_title_page(question_set, profile))
            story.append(PageBreak())
            
            # Table of contents
            story.extend(self._create_pdf_toc(question_set))
            story.append(PageBreak())
            
            # Profile summary
            story.extend(self._create_pdf_profile_summary(profile))
            story.append(PageBreak())
            
            # Questions by category
            story.extend(self._create_pdf_questions(
                question_set, 
                include_answers, 
                include_rationale
            ))
            
            # Build PDF
            doc.build(story)
            buffer.seek(0)
            
            logger.info(f"PDF export completed for question set {question_set.id}")
            return buffer
            
        except Exception as e:
            logger.error(f"Error generating PDF export: {str(e)}")
            raise

    async def export_to_docx(
        self, 
        question_set: QuestionSet, 
        profile: CandidateProfile,
        include_answers: bool = False,
        include_rationale: bool = True
    ) -> BytesIO:
        """
        Export questionnaire to Word document format
        
        Args:
            question_set: The question set to export
            profile: Candidate profile information
            include_answers: Whether to include suggested answers
            include_rationale: Whether to include question rationale
            
        Returns:
            BytesIO: Word document content
        """
        try:
            logger.info(f"Generating DOCX export for question set {question_set.id}")
            
            doc = Document()
            
            # Set up styles
            self._setup_docx_styles(doc)
            
            # Title page
            self._create_docx_title_page(doc, question_set, profile)
            doc.add_page_break()
            
            # Profile summary
            self._create_docx_profile_summary(doc, profile)
            doc.add_page_break()
            
            # Questions by category
            self._create_docx_questions(
                doc, 
                question_set, 
                include_answers, 
                include_rationale
            )
            
            # Save to buffer
            buffer = BytesIO()
            doc.save(buffer)
            buffer.seek(0)
            
            logger.info(f"DOCX export completed for question set {question_set.id}")
            return buffer
            
        except Exception as e:
            logger.error(f"Error generating DOCX export: {str(e)}")
            raise

    async def export_to_json(
        self, 
        question_set: QuestionSet, 
        profile: CandidateProfile,
        include_metadata: bool = True
    ) -> Dict[str, Any]:
        """
        Export questionnaire to JSON format
        
        Args:
            question_set: The question set to export
            profile: Candidate profile information
            include_metadata: Whether to include metadata
            
        Returns:
            Dict: JSON-serializable data structure
        """
        try:
            logger.info(f"Generating JSON export for question set {question_set.id}")
            
            export_data = {
                "export_info": {
                    "format": "json",
                    "version": "1.0",
                    "exported_at": datetime.utcnow().isoformat(),
                    "exported_by": "RAG Interview Prep System"
                },
                "profile": {
                    "id": profile.id,
                    "personal_info": {
                        "name": f"{profile.personal_info.first_name} {profile.personal_info.last_name}",
                        "email": profile.personal_info.email,
                        "location": profile.personal_info.location
                    },
                    "target_role": {
                        "title": profile.target_role.title,
                        "level": profile.target_role.level.value,
                        "industry": profile.target_role.industry
                    },
                    "experience": {
                        "total_years": profile.experience.total_years,
                        "current_role": profile.experience.current_role,
                        "current_company": profile.experience.current_company,
                        "education_level": profile.experience.education_level.value
                    }
                },
                "question_set": {
                    "id": question_set.id,
                    "created_at": question_set.created_at.isoformat(),
                    "metadata": {
                        "total_questions": question_set.metadata.total_questions,
                        "category_counts": {
                            category.value: count 
                            for category, count in question_set.metadata.category_counts.items()
                        },
                        "average_difficulty": question_set.metadata.average_difficulty,
                        "estimated_duration": question_set.metadata.estimated_duration,
                        "focus_areas": question_set.metadata.focus_areas
                    },
                    "questions": [
                        {
                            "id": q.id,
                            "category": q.category.value,
                            "type": q.type.value,
                            "difficulty": q.difficulty.value,
                            "content": q.content,
                            "context": q.context,
                            "rationale": q.rationale,
                            "suggested_answer": q.suggested_answer,
                            "time_allocation": q.time_allocation,
                            "tags": q.tags,
                            "relevance_score": q.relevance_score,
                            "generated_at": q.generated_at.isoformat()
                        }
                        for q in question_set.questions
                    ]
                }
            }
            
            if include_metadata:
                export_data["statistics"] = self._calculate_export_statistics(question_set)
            
            logger.info(f"JSON export completed for question set {question_set.id}")
            return export_data
            
        except Exception as e:
            logger.error(f"Error generating JSON export: {str(e)}")
            raise

    def _create_pdf_title_page(self, question_set: QuestionSet, profile: CandidateProfile) -> List:
        """Create PDF title page"""
        story = []
        
        # Title
        story.append(Paragraph("Interview Preparation Questionnaire", self.styles['CustomTitle']))
        story.append(Spacer(1, 0.5*inch))
        
        # Candidate info
        story.append(Paragraph(
            f"Prepared for: {profile.personal_info.first_name} {profile.personal_info.last_name}",
            self.styles['Heading2']
        ))
        story.append(Paragraph(
            f"Target Role: {profile.target_role.title}",
            self.styles['Normal']
        ))
        story.append(Paragraph(
            f"Experience Level: {profile.target_role.level.value.title()}",
            self.styles['Normal']
        ))
        story.append(Spacer(1, 0.3*inch))
        
        # Generation info
        story.append(Paragraph(
            f"Generated on: {question_set.created_at.strftime('%B %d, %Y')}",
            self.styles['Normal']
        ))
        story.append(Paragraph(
            f"Total Questions: {question_set.metadata.total_questions}",
            self.styles['Normal']
        ))
        story.append(Paragraph(
            f"Estimated Duration: {question_set.metadata.estimated_duration} minutes",
            self.styles['Normal']
        ))
        
        return story

    def _create_pdf_toc(self, question_set: QuestionSet) -> List:
        """Create PDF table of contents"""
        story = []
        
        story.append(Paragraph("Table of Contents", self.styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        # TOC entries
        toc_data = [
            ["Section", "Questions", "Page"],
            ["Profile Summary", "-", "3"]
        ]
        
        page_num = 4
        for category, count in question_set.metadata.category_counts.items():
            category_name = category.value.replace('_', ' ').title()
            toc_data.append([category_name, str(count), str(page_num)])
            page_num += 1
        
        toc_table = Table(toc_data, colWidths=[4*inch, 1*inch, 1*inch])
        toc_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(toc_table)
        return story

    def _create_pdf_profile_summary(self, profile: CandidateProfile) -> List:
        """Create PDF profile summary"""
        story = []
        
        story.append(Paragraph("Candidate Profile Summary", self.styles['Heading1']))
        story.append(Spacer(1, 0.2*inch))
        
        # Profile data
        profile_data = [
            ["Name", f"{profile.personal_info.first_name} {profile.personal_info.last_name}"],
            ["Email", profile.personal_info.email],
            ["Location", profile.personal_info.location or "Not specified"],
            ["Target Role", profile.target_role.title],
            ["Experience Level", profile.target_role.level.value.title()],
            ["Total Experience", f"{profile.experience.total_years} years"],
            ["Current Role", profile.experience.current_role or "Not specified"],
            ["Current Company", profile.experience.current_company or "Not specified"],
            ["Education", profile.experience.education_level.value.replace('_', ' ').title()]
        ]
        
        profile_table = Table(profile_data, colWidths=[2*inch, 4*inch])
        profile_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP')
        ]))
        
        story.append(profile_table)
        return story

    def _create_pdf_questions(
        self, 
        question_set: QuestionSet, 
        include_answers: bool, 
        include_rationale: bool
    ) -> List:
        """Create PDF questions section"""
        story = []
        
        # Group questions by category
        questions_by_category = {}
        for question in question_set.questions:
            if question.category not in questions_by_category:
                questions_by_category[question.category] = []
            questions_by_category[question.category].append(question)
        
        # Create sections for each category
        for category, questions in questions_by_category.items():
            category_name = category.value.replace('_', ' ').title()
            story.append(Paragraph(f"{category_name} Questions", self.styles['SectionHeader']))
            story.append(Spacer(1, 0.1*inch))
            
            for i, question in enumerate(questions, 1):
                # Question number and content
                story.append(Paragraph(
                    f"Q{i}. {question.content}",
                    self.styles['Question']
                ))
                
                # Question metadata
                metadata_text = f"Difficulty: {question.difficulty.value.title()}"
                if question.time_allocation:
                    metadata_text += f" | Time: {question.time_allocation} min"
                metadata_text += f" | Relevance: {question.relevance_score:.1f}/1.0"
                
                story.append(Paragraph(metadata_text, self.styles['Answer']))
                
                # Context
                if question.context:
                    story.append(Paragraph(f"Context: {question.context}", self.styles['Answer']))
                
                # Rationale
                if include_rationale and question.rationale:
                    story.append(Paragraph(f"Rationale: {question.rationale}", self.styles['Answer']))
                
                # Suggested answer
                if include_answers and question.suggested_answer:
                    story.append(Paragraph(f"Suggested Answer: {question.suggested_answer}", self.styles['Answer']))
                
                story.append(Spacer(1, 0.1*inch))
            
            story.append(PageBreak())
        
        return story

    def _setup_docx_styles(self, doc: Document):
        """Setup custom styles for Word document"""
        styles = doc.styles
        
        # Title style
        title_style = styles.add_style('CustomTitle', WD_STYLE_TYPE.PARAGRAPH)
        title_style.font.name = 'Arial'
        title_style.font.size = Pt(24)
        title_style.font.bold = True
        title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_style.paragraph_format.space_after = Pt(30)
        
        # Section header style
        section_style = styles.add_style('SectionHeader', WD_STYLE_TYPE.PARAGRAPH)
        section_style.font.name = 'Arial'
        section_style.font.size = Pt(16)
        section_style.font.bold = True
        section_style.paragraph_format.space_before = Pt(20)
        section_style.paragraph_format.space_after = Pt(12)
        
        # Question style
        question_style = styles.add_style('QuestionStyle', WD_STYLE_TYPE.PARAGRAPH)
        question_style.font.name = 'Arial'
        question_style.font.size = Pt(12)
        question_style.font.bold = True
        question_style.paragraph_format.space_before = Pt(10)
        question_style.paragraph_format.space_after = Pt(8)
        question_style.paragraph_format.left_indent = Inches(0.25)

    def _create_docx_title_page(self, doc: Document, question_set: QuestionSet, profile: CandidateProfile):
        """Create Word document title page"""
        # Title
        title = doc.add_paragraph("Interview Preparation Questionnaire", style='CustomTitle')
        
        # Candidate info
        doc.add_paragraph(f"Prepared for: {profile.personal_info.first_name} {profile.personal_info.last_name}", style='Heading 2')
        doc.add_paragraph(f"Target Role: {profile.target_role.title}")
        doc.add_paragraph(f"Experience Level: {profile.target_role.level.value.title()}")
        
        # Generation info
        doc.add_paragraph(f"Generated on: {question_set.created_at.strftime('%B %d, %Y')}")
        doc.add_paragraph(f"Total Questions: {question_set.metadata.total_questions}")
        doc.add_paragraph(f"Estimated Duration: {question_set.metadata.estimated_duration} minutes")

    def _create_docx_profile_summary(self, doc: Document, profile: CandidateProfile):
        """Create Word document profile summary"""
        doc.add_paragraph("Candidate Profile Summary", style='Heading 1')
        
        # Create table for profile data
        table = doc.add_table(rows=9, cols=2)
        table.style = 'Table Grid'
        
        profile_data = [
            ("Name", f"{profile.personal_info.first_name} {profile.personal_info.last_name}"),
            ("Email", profile.personal_info.email),
            ("Location", profile.personal_info.location or "Not specified"),
            ("Target Role", profile.target_role.title),
            ("Experience Level", profile.target_role.level.value.title()),
            ("Total Experience", f"{profile.experience.total_years} years"),
            ("Current Role", profile.experience.current_role or "Not specified"),
            ("Current Company", profile.experience.current_company or "Not specified"),
            ("Education", profile.experience.education_level.value.replace('_', ' ').title())
        ]
        
        for i, (label, value) in enumerate(profile_data):
            table.cell(i, 0).text = label
            table.cell(i, 1).text = value
            table.cell(i, 0).paragraphs[0].runs[0].font.bold = True

    def _create_docx_questions(
        self, 
        doc: Document, 
        question_set: QuestionSet, 
        include_answers: bool, 
        include_rationale: bool
    ):
        """Create Word document questions section"""
        # Group questions by category
        questions_by_category = {}
        for question in question_set.questions:
            if question.category not in questions_by_category:
                questions_by_category[question.category] = []
            questions_by_category[question.category].append(question)
        
        # Create sections for each category
        for category, questions in questions_by_category.items():
            category_name = category.value.replace('_', ' ').title()
            doc.add_paragraph(f"{category_name} Questions", style='SectionHeader')
            
            for i, question in enumerate(questions, 1):
                # Question
                doc.add_paragraph(f"Q{i}. {question.content}", style='QuestionStyle')
                
                # Metadata
                metadata_text = f"Difficulty: {question.difficulty.value.title()}"
                if question.time_allocation:
                    metadata_text += f" | Time: {question.time_allocation} min"
                metadata_text += f" | Relevance: {question.relevance_score:.1f}/1.0"
                
                doc.add_paragraph(metadata_text)
                
                # Context
                if question.context:
                    doc.add_paragraph(f"Context: {question.context}")
                
                # Rationale
                if include_rationale and question.rationale:
                    doc.add_paragraph(f"Rationale: {question.rationale}")
                
                # Suggested answer
                if include_answers and question.suggested_answer:
                    doc.add_paragraph(f"Suggested Answer: {question.suggested_answer}")
                
                doc.add_paragraph()  # Empty line
            
            doc.add_page_break()

    def _calculate_export_statistics(self, question_set: QuestionSet) -> Dict[str, Any]:
        """Calculate statistics for export metadata"""
        questions = question_set.questions
        
        # Difficulty distribution
        difficulty_counts = {}
        for question in questions:
            difficulty = question.difficulty.value
            difficulty_counts[difficulty] = difficulty_counts.get(difficulty, 0) + 1
        
        # Type distribution
        type_counts = {}
        for question in questions:
            q_type = question.type.value
            type_counts[q_type] = type_counts.get(q_type, 0) + 1
        
        # Relevance score statistics
        relevance_scores = [q.relevance_score for q in questions]
        avg_relevance = sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0
        min_relevance = min(relevance_scores) if relevance_scores else 0
        max_relevance = max(relevance_scores) if relevance_scores else 0
        
        return {
            "difficulty_distribution": difficulty_counts,
            "type_distribution": type_counts,
            "relevance_statistics": {
                "average": round(avg_relevance, 2),
                "minimum": round(min_relevance, 2),
                "maximum": round(max_relevance, 2)
            },
            "tags_used": list(set(tag for question in questions for tag in question.tags))
        }