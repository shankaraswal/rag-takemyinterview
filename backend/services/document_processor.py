"""
Advanced document processing service for text extraction, entity recognition, and semantic analysis
"""
import os
import re
import uuid
import json
import logging
from typing import List, Dict, Any, Optional, Tuple, Set
from pathlib import Path
from datetime import datetime
import aiofiles
import PyPDF2
from docx import Document as DocxDocument
from docx.shared import Inches
from io import BytesIO
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from nltk.chunk import ne_chunk
from nltk.tag import pos_tag
from collections import Counter, defaultdict

from models.document import (
    DocumentContent, DocumentChunk, ExtractedEntity, DocumentMetadata,
    ChunkMetadata, EntityType, ProcessingStatus
)
from services.vector_database import VectorDatabase, VectorDatabaseManager
from services.semantic_chunker import SemanticChunker

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

try:
    nltk.data.find('taggers/averaged_perceptron_tagger')
except LookupError:
    nltk.download('averaged_perceptron_tagger')

try:
    nltk.data.find('chunkers/maxent_ne_chunker')
except LookupError:
    nltk.download('maxent_ne_chunker')

try:
    nltk.data.find('corpora/words')
except LookupError:
    nltk.download('words')

# Initialize spaCy model for advanced NLP (disabled for now due to installation issues)
nlp = None
logging.warning("spaCy disabled for compatibility. Using NLTK-only entity extraction.")

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Advanced service for processing uploaded documents with enhanced NLP capabilities"""
    
    def __init__(self, upload_dir: str = "./data/uploads", vector_db_path: str = "./data/vector_db"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize vector database and semantic chunker
        self.vector_db_manager = VectorDatabaseManager(base_path=vector_db_path)
        self.vector_db = self.vector_db_manager.get_database()
        self.semantic_chunker = SemanticChunker(
            vector_db=self.vector_db,
            chunk_size=500,
            chunk_overlap=50,
            min_chunk_size=100
        )
        
        # Initialize stopwords
        try:
            self.stop_words = set(stopwords.words('english'))
        except:
            self.stop_words = set()
        
        # Enhanced entity extraction patterns with better coverage
        self.entity_patterns = {
            EntityType.COMPANY: [
                # Formal company suffixes
                r'\b[A-Z][a-zA-Z\s&\-\.]{1,40}(?:\s+(?:Inc|LLC|Corp|Corporation|Ltd|Limited|Co\.|Company|LP|LLP|PC|PLLC)\.?)\b',
                # Well-known companies without suffixes
                r'\b(?:Google|Microsoft|Apple|Amazon|Meta|Facebook|Netflix|Tesla|Uber|Airbnb|Spotify|Oracle|IBM|Intel|Cisco|Adobe|Salesforce|Twitter|LinkedIn|Snapchat|Pinterest|Dropbox|Slack|Zoom|Shopify|Square|PayPal|eBay|Etsy|Twilio|Stripe|Atlassian|ServiceNow|Workday|Palantir|Snowflake|MongoDB|Redis|Elastic|Databricks|Confluent|HashiCorp|GitLab|GitHub|Figma|Canva|Notion|Airtable|Zapier|HubSpot|Mailchimp|Zendesk|Intercom|Segment|Amplitude|Mixpanel|Looker|Tableau|Splunk|New Relic|Datadog|PagerDuty|Okta|Auth0|Twilio|SendGrid|Cloudflare|Fastly|Vercel|Netlify|Heroku|DigitalOcean|Linode|Vultr)\b',
                # Generic company patterns
                r'\b[A-Z][a-zA-Z\s&\-\.]{2,30}(?:\s+(?:Technologies|Systems|Solutions|Services|Consulting|Group|Partners|Associates|Ventures|Capital|Holdings|Enterprises|International|Global|Worldwide))\b'
            ],
            EntityType.ROLE: [
                # Engineering roles
                r'\b(?:Senior|Lead|Principal|Staff|Distinguished|Chief)\s+(?:Software|Systems|Platform|Infrastructure|Security|DevOps|Site Reliability|Machine Learning|Data|AI|Full[- ]?Stack|Front[- ]?End|Back[- ]?End|Mobile|Web|Cloud|Blockchain)\s+Engineer\b',
                r'\b(?:Software|Systems|Platform|Infrastructure|Security|DevOps|Site Reliability|Machine Learning|Data|AI|Full[- ]?Stack|Front[- ]?End|Back[- ]?End|Mobile|Web|Cloud|Blockchain)\s+(?:Engineer|Developer|Architect)\b',
                # Management roles
                r'\b(?:Engineering|Technical|Product|Project|Program|Development|Operations|Security|Data|AI|ML)\s+(?:Manager|Director|VP|Vice President|Lead|Head)\b',
                r'\b(?:Senior|Principal|Staff|Lead)\s+(?:Manager|Director|Architect|Consultant|Analyst|Specialist|Scientist)\b',
                # Executive roles
                r'\b(?:CEO|CTO|CIO|CPO|CMO|CFO|COO|CISO|CDO|Chief\s+(?:Executive|Technology|Information|Product|Marketing|Financial|Operating|Security|Data)\s+Officer)\b',
                r'\b(?:Founder|Co-Founder|President|Vice President|VP|Director|Head of|Manager)\b',
                # Specialized roles
                r'\b(?:Product|Program|Project|Scrum|Agile)\s+Manager\b',
                r'\b(?:Data|Research|Applied|Machine Learning|AI)\s+Scientist\b',
                r'\b(?:Business|Data|Systems|Security|Financial|Marketing)\s+Analyst\b',
                r'\b(?:UX|UI|Product|Graphic|Visual)\s+Designer\b',
                r'\b(?:Technical|Solutions|Sales|Customer Success|Implementation)\s+(?:Consultant|Specialist|Engineer|Manager)\b'
            ],
            EntityType.TECHNOLOGY: [
                # Programming languages
                r'\b(?:Python|JavaScript|TypeScript|Java|C\+\+|C#|Go|Rust|Swift|Kotlin|PHP|Ruby|Scala|R|MATLAB|Perl|Haskell|Clojure|Erlang|Elixir|F#|Dart|Julia|Lua|Shell|Bash|PowerShell|SQL|HTML|CSS|SASS|SCSS|Less)\b',
                # Frameworks and libraries
                r'\b(?:React|Angular|Vue\.js|Svelte|Next\.js|Nuxt\.js|Gatsby|Express\.js|Node\.js|Django|Flask|FastAPI|Spring|Spring Boot|Laravel|Rails|Ruby on Rails|ASP\.NET|\.NET Core|Blazor|Phoenix|Gin|Echo|Fiber|Actix|Rocket|Vapor|Kitura|Ktor|Quarkus|Micronaut|Helidon)\b',
                # Databases
                r'\b(?:MySQL|PostgreSQL|SQLite|MongoDB|Redis|Elasticsearch|Cassandra|DynamoDB|CouchDB|Neo4j|InfluxDB|TimescaleDB|ClickHouse|BigQuery|Snowflake|Redshift|Athena|Presto|Trino|Apache Spark|Apache Kafka|RabbitMQ|Apache Pulsar|NATS)\b',
                # Cloud and DevOps
                r'\b(?:AWS|Azure|GCP|Google Cloud|DigitalOcean|Heroku|Vercel|Netlify|Docker|Kubernetes|Helm|Terraform|Ansible|Chef|Puppet|Jenkins|GitLab CI|GitHub Actions|CircleCI|Travis CI|Bamboo|TeamCity|Octopus Deploy)\b',
                # Tools and platforms
                r'\b(?:Git|GitHub|GitLab|Bitbucket|SVN|Mercurial|Jira|Confluence|Trello|Asana|Slack|Discord|Teams|Zoom|Figma|Sketch|Adobe XD|InVision|Zeplin|Abstract|Principle|Framer|Webflow|WordPress|Drupal|Magento|Shopify|WooCommerce)\b',
                # Testing and monitoring
                r'\b(?:Jest|Mocha|Chai|Cypress|Selenium|Playwright|Puppeteer|TestCafe|Karma|Jasmine|JUnit|TestNG|pytest|unittest|RSpec|Minitest|PHPUnit|Prometheus|Grafana|New Relic|Datadog|Splunk|ELK Stack|Logstash|Kibana|Fluentd|Jaeger|Zipkin)\b',
                # Mobile and game development
                r'\b(?:React Native|Flutter|Xamarin|Ionic|Cordova|PhoneGap|Unity|Unreal Engine|Godot|Cocos2d|Three\.js|Babylon\.js|A-Frame|WebGL|OpenGL|DirectX|Vulkan|Metal)\b'
            ],
            EntityType.SKILL: [
                # Technical skills
                r'\b(?:Machine Learning|Deep Learning|Artificial Intelligence|AI|Natural Language Processing|NLP|Computer Vision|Data Science|Data Analysis|Data Engineering|Big Data|Analytics|Statistics|Statistical Analysis|Predictive Modeling|Data Mining|Business Intelligence|ETL|Data Warehousing)\b',
                r'\b(?:Software Development|Web Development|Mobile Development|Full[- ]?Stack Development|Front[- ]?End Development|Back[- ]?End Development|API Development|Microservices|Distributed Systems|System Design|Software Architecture|Database Design|UI/UX Design|User Experience|User Interface)\b',
                r'\b(?:DevOps|CI/CD|Continuous Integration|Continuous Deployment|Infrastructure as Code|Cloud Computing|Containerization|Orchestration|Monitoring|Logging|Security|Cybersecurity|Information Security|Network Security|Application Security)\b',
                r'\b(?:Agile|Scrum|Kanban|Lean|Waterfall|Project Management|Product Management|Program Management|Change Management|Risk Management|Quality Assurance|QA|Testing|Test Automation|Performance Testing|Load Testing|Security Testing)\b',
                # Soft skills
                r'\b(?:Leadership|Team Leadership|People Management|Strategic Planning|Problem Solving|Critical Thinking|Analytical Thinking|Creative Thinking|Innovation|Communication|Written Communication|Verbal Communication|Presentation|Public Speaking|Negotiation|Collaboration|Teamwork|Cross-functional Collaboration)\b',
                r'\b(?:Mentoring|Coaching|Training|Teaching|Knowledge Transfer|Documentation|Technical Writing|Requirements Gathering|Stakeholder Management|Customer Relations|Client Management|Vendor Management|Budget Management|Resource Management)\b'
            ],
            EntityType.DATE: [
                # Various date formats
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b',
                r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b',
                r'\b\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{4}\b',
                r'\b\d{4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,2}\b',
                r'\b\d{4}\s*[-–—]\s*\d{4}\b',  # Year ranges
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\s*[-–—]\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b',
                r'\b(?:Present|Current|Now|Ongoing|Today)\b'
            ],
            EntityType.LOCATION: [
                # City, State/Province patterns
                r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z]{2}(?:\s+\d{5}(?:-\d{4})?)?\b',  # US format with optional ZIP
                r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',  # International format
                # Major cities (expanded list)
                r'\b(?:New York|Los Angeles|Chicago|Houston|Phoenix|Philadelphia|San Antonio|San Diego|Dallas|San Jose|Austin|Jacksonville|Fort Worth|Columbus|Charlotte|San Francisco|Indianapolis|Seattle|Denver|Washington|Boston|El Paso|Nashville|Detroit|Oklahoma City|Portland|Las Vegas|Memphis|Louisville|Baltimore|Milwaukee|Albuquerque|Tucson|Fresno|Sacramento|Kansas City|Long Beach|Mesa|Atlanta|Colorado Springs|Virginia Beach|Raleigh|Omaha|Miami|Oakland|Minneapolis|Tulsa|Wichita|New Orleans|Arlington|Cleveland|Tampa|Bakersfield|Aurora|Honolulu|Anaheim|Santa Ana|Corpus Christi|Riverside|Lexington|Stockton|Toledo|St\. Paul|Newark|Greensboro|Plano|Henderson|Lincoln|Buffalo|Jersey City|Chula Vista|Fort Wayne|Orlando|St\. Petersburg|Chandler|Laredo|Norfolk|Durham|Madison|Lubbock|Irvine|Winston-Salem|Glendale|Garland|Hialeah|Reno|Chesapeake|Gilbert|Baton Rouge|Irving|Scottsdale|North Las Vegas|Fremont|Boise|Richmond|San Bernardino|Birmingham|Spokane|Rochester|Des Moines|Modesto|Fayetteville|Tacoma|Oxnard|Fontana|Montgomery|Moreno Valley|Shreveport|Yonkers|Akron|Huntington Beach|Little Rock|Augusta|Amarillo|Mobile|Grand Rapids|Salt Lake City|Tallahassee|Huntsville|Grand Prairie|Knoxville|Worcester|Newport News|Brownsville|Overland Park|Santa Clarita|Providence|Garden Grove|Chattanooga|Oceanside|Jackson|Fort Lauderdale|Santa Rosa|Rancho Cucamonga|Port St\. Lucie|Tempe|Ontario|Vancouver|Cape Coral|Sioux Falls|Springfield|Peoria|Pembroke Pines|Elk Grove|Salem|Lancaster|Corona|Eugene|Palmdale|Salinas|Pasadena|Fort Collins|Hayward|Pomona|Cary|Rockford|Alexandria|Escondido|McKinney|Joliet|Sunnyvale)\b',
                # International cities
                r'\b(?:London|Paris|Berlin|Madrid|Rome|Amsterdam|Brussels|Vienna|Prague|Budapest|Warsaw|Stockholm|Oslo|Copenhagen|Helsinki|Dublin|Zurich|Geneva|Barcelona|Milan|Munich|Frankfurt|Hamburg|Cologne|Lyon|Marseille|Nice|Toulouse|Lisbon|Porto|Athens|Istanbul|Moscow|St\. Petersburg|Kiev|Minsk|Riga|Vilnius|Tallinn|Tokyo|Osaka|Kyoto|Seoul|Beijing|Shanghai|Hong Kong|Singapore|Bangkok|Manila|Jakarta|Kuala Lumpur|Mumbai|Delhi|Bangalore|Chennai|Hyderabad|Pune|Kolkata|Sydney|Melbourne|Brisbane|Perth|Adelaide|Auckland|Wellington|Toronto|Montreal|Vancouver|Calgary|Ottawa|Mexico City|Guadalajara|Monterrey|São Paulo|Rio de Janeiro|Buenos Aires|Santiago|Lima|Bogotá|Caracas|Quito|La Paz|Montevideo|Asunción|Cairo|Lagos|Johannesburg|Cape Town|Nairobi|Casablanca|Tunis|Algiers|Tel Aviv|Dubai|Riyadh|Kuwait City|Doha|Abu Dhabi|Muscat|Manama)\b',
                # Countries
                r'\b(?:United States|USA|US|Canada|Mexico|Brazil|Argentina|Chile|Colombia|Peru|Venezuela|Ecuador|Bolivia|Uruguay|Paraguay|Guyana|Suriname|French Guiana|United Kingdom|UK|England|Scotland|Wales|Northern Ireland|Ireland|France|Germany|Italy|Spain|Portugal|Netherlands|Belgium|Switzerland|Austria|Sweden|Norway|Denmark|Finland|Iceland|Poland|Czech Republic|Slovakia|Hungary|Romania|Bulgaria|Croatia|Slovenia|Serbia|Bosnia|Montenegro|Macedonia|Albania|Greece|Turkey|Russia|Ukraine|Belarus|Lithuania|Latvia|Estonia|China|Japan|South Korea|North Korea|India|Pakistan|Bangladesh|Sri Lanka|Nepal|Bhutan|Myanmar|Thailand|Vietnam|Cambodia|Laos|Malaysia|Singapore|Indonesia|Philippines|Brunei|Australia|New Zealand|Papua New Guinea|Fiji|Egypt|Libya|Tunisia|Algeria|Morocco|Sudan|Ethiopia|Kenya|Tanzania|Uganda|Rwanda|Burundi|Democratic Republic of Congo|Republic of Congo|Central African Republic|Chad|Niger|Nigeria|Ghana|Ivory Coast|Burkina Faso|Mali|Senegal|Guinea|Sierra Leone|Liberia|Mauritania|Gambia|Guinea-Bissau|Cape Verde|São Tomé and Príncipe|Equatorial Guinea|Gabon|Cameroon|South Africa|Namibia|Botswana|Zimbabwe|Zambia|Malawi|Mozambique|Madagascar|Mauritius|Seychelles|Comoros|Djibouti|Eritrea|Somalia|Israel|Palestine|Lebanon|Syria|Jordan|Iraq|Iran|Afghanistan|Saudi Arabia|Yemen|Oman|UAE|Qatar|Bahrain|Kuwait)\b'
            ],
            EntityType.EDUCATION: [
                # Degree types with fields
                r'\b(?:Bachelor|Master|PhD|Doctorate|Associate|Certificate|Diploma)\s+(?:of\s+)?(?:Science|Arts|Engineering|Business|Fine Arts|Applied Science|Philosophy|Medicine|Law|Education|Nursing|Social Work|Public Health|Public Administration|Divinity|Theology)\s+(?:in\s+)?[A-Za-z\s&\-]+\b',
                r'\b(?:BS|BA|MS|MA|MBA|PhD|MD|JD|LLB|LLM|EdD|DDS|PharmD|DVM|DO|DNP|DSW|DPT|OTD|AuD|PsyD|ThD|MDiv|MSW|MPH|MPA|MFA|MEd|MSN|RN|BSN|MSN|DNP)\s+(?:in\s+)?[A-Za-z\s&\-]*\b',
                # Educational institutions
                r'\b(?:University|College|Institute|School|Academy)\s+of\s+[A-Za-z\s&\-]+\b',
                r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:University|College|Institute|School|Academy|Tech|Polytechnic)\b',
                # Well-known institutions
                r'\b(?:Harvard|MIT|Stanford|Berkeley|Caltech|Princeton|Yale|Columbia|UPenn|Cornell|Dartmouth|Brown|Northwestern|Duke|Vanderbilt|Rice|Notre Dame|Georgetown|Carnegie Mellon|Emory|UCLA|USC|NYU|Boston University|Northeastern|Tufts|Brandeis|Case Western|Washington University|Georgia Tech|University of Michigan|University of Virginia|University of North Carolina|University of Florida|University of Texas|University of California|University of Washington|University of Wisconsin|University of Illinois|University of Minnesota|University of Maryland|University of Georgia|University of Arizona|Arizona State University|Ohio State University|Penn State|Purdue|Indiana University|Iowa State|Kansas State|Missouri|Nebraska|Oklahoma|Texas A&M|Virginia Tech|NC State|Clemson|Auburn|Alabama|LSU|Mississippi State|Arkansas|Tennessee|Kentucky|South Carolina|Florida State|Miami|UCF|USF|FIU|Nova Southeastern)\b'
            ]
        }
        
        # Document structure patterns
        self.structure_patterns = {
            'header': [
                r'^[A-Z\s]{3,}$',  # All caps headers
                r'^[A-Z][a-z\s]+:?\s*$',  # Title case headers
                r'^\d+\.\s+[A-Z][a-z\s]+$',  # Numbered headers
                r'^[A-Z][A-Z\s]+[A-Z]$'  # Headers in all caps
            ],
            'list_item': [
                r'^\s*[-•*]\s+',  # Bullet points
                r'^\s*\d+\.\s+',  # Numbered lists
                r'^\s*[a-zA-Z]\.\s+',  # Lettered lists
                r'^\s*[ivxlcdm]+\.\s+',  # Roman numerals
                r'^\s*\([a-zA-Z0-9]+\)\s+'  # Parenthetical lists
            ],
            'contact_info': [
                r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',  # Email
                r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',  # Phone
                r'\bhttps?://[^\s]+\b',  # URLs
                r'\blinkedin\.com/in/[^\s]+\b',  # LinkedIn
                r'\bgithub\.com/[^\s]+\b'  # GitHub
            ]
        }
    
    async def save_file(self, file_content: bytes, filename: str) -> str:
        """Save uploaded file and return file path"""
        file_id = str(uuid.uuid4())
        file_extension = Path(filename).suffix
        file_path = self.upload_dir / f"{file_id}{file_extension}"
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_content)
        
        return str(file_path)
    
    async def extract_text(self, file_path: str) -> Tuple[str, DocumentMetadata]:
        """Extract text from document based on file type"""
        file_path_obj = Path(file_path)
        file_extension = file_path_obj.suffix.lower()
        
        try:
            if file_extension == '.pdf':
                return await self._extract_pdf_text(file_path)
            elif file_extension in ['.docx', '.doc']:
                return await self._extract_docx_text(file_path)
            elif file_extension == '.txt':
                return await self._extract_txt_text(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_extension}")
        
        except Exception as e:
            raise Exception(f"Failed to extract text: {str(e)}")
    
    async def _extract_pdf_text(self, file_path: str) -> Tuple[str, DocumentMetadata]:
        """Extract text from PDF file with enhanced metadata preservation"""
        text_content = []
        page_texts = []
        metadata = DocumentMetadata()
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Extract comprehensive metadata
                if pdf_reader.metadata:
                    metadata.author = pdf_reader.metadata.get('/Author')
                    metadata.created_date = self._parse_pdf_date(pdf_reader.metadata.get('/CreationDate'))
                    metadata.modified_date = self._parse_pdf_date(pdf_reader.metadata.get('/ModDate'))
                
                metadata.page_count = len(pdf_reader.pages)
                
                # Extract text from all pages with structure preservation
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            # Clean and normalize the text
                            cleaned_text = self._clean_extracted_text(page_text)
                            page_texts.append({
                                'page_number': page_num + 1,
                                'text': cleaned_text,
                                'char_count': len(cleaned_text)
                            })
                            text_content.append(f"[Page {page_num + 1}]\n{cleaned_text}")
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num + 1}: {e}")
                        continue
                
                full_text = '\n\n'.join(text_content)
                metadata.word_count = len(full_text.split())
                
                # Detect document language
                metadata.language = self._detect_language(full_text)
                
                return full_text, metadata
        
        except Exception as e:
            raise Exception(f"PDF extraction failed: {str(e)}")
    
    def _parse_pdf_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse PDF date string to datetime object"""
        if not date_str:
            return None
        
        try:
            # PDF date format: D:YYYYMMDDHHmmSSOHH'mm'
            if date_str.startswith('D:'):
                date_str = date_str[2:]
            
            # Extract just the date part (first 8 characters: YYYYMMDD)
            if len(date_str) >= 8:
                year = int(date_str[:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                return datetime(year, month, day)
        except (ValueError, IndexError):
            pass
        
        return None
    
    def _clean_extracted_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace while preserving structure
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Remove excessive spaces but keep single spaces
            cleaned_line = re.sub(r'\s+', ' ', line.strip())
            if cleaned_line:
                cleaned_lines.append(cleaned_line)
        
        # Join lines with proper spacing
        cleaned_text = '\n'.join(cleaned_lines)
        
        # Fix common OCR/extraction issues
        cleaned_text = re.sub(r'([a-z])([A-Z])', r'\1 \2', cleaned_text)  # Add space between camelCase
        cleaned_text = re.sub(r'(\w)([.!?])([A-Z])', r'\1\2 \3', cleaned_text)  # Add space after punctuation
        
        return cleaned_text
    
    def _detect_language(self, text: str) -> str:
        """Detect document language (basic implementation)"""
        if not text:
            return 'en'
        
        # Simple heuristic based on common English words
        english_indicators = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
        text_lower = text.lower()
        
        english_count = sum(1 for word in english_indicators if word in text_lower)
        
        # If we find several English indicators, assume English
        if english_count >= 3:
            return 'en'
        
        return 'unknown'
    
    async def _extract_docx_text(self, file_path: str) -> Tuple[str, DocumentMetadata]:
        """Extract text from DOCX file with enhanced structure preservation"""
        try:
            doc = DocxDocument(file_path)
            
            # Extract text with structure information
            text_content = []
            structure_info = []
            
            # Process paragraphs with style information
            for para in doc.paragraphs:
                if para.text.strip():
                    cleaned_text = self._clean_extracted_text(para.text)
                    
                    # Detect if this is a header based on style
                    is_header = False
                    if para.style and para.style.name:
                        style_name = para.style.name.lower()
                        is_header = any(header_word in style_name for header_word in ['heading', 'title', 'header'])
                    
                    # Also check text patterns for headers
                    if not is_header:
                        is_header = self._is_likely_header(cleaned_text)
                    
                    if is_header:
                        text_content.append(f"\n## {cleaned_text}\n")
                        structure_info.append({'type': 'header', 'text': cleaned_text})
                    else:
                        text_content.append(cleaned_text)
                        structure_info.append({'type': 'paragraph', 'text': cleaned_text})
            
            # Extract text from tables with structure preservation
            for table_idx, table in enumerate(doc.tables):
                table_text = f"\n[Table {table_idx + 1}]\n"
                table_rows = []
                
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        cell_text = self._clean_extracted_text(cell.text)
                        if cell_text:
                            row_text.append(cell_text)
                    
                    if row_text:
                        row_content = ' | '.join(row_text)
                        table_rows.append(row_content)
                
                if table_rows:
                    table_text += '\n'.join(table_rows)
                    text_content.append(table_text)
                    structure_info.append({'type': 'table', 'rows': len(table_rows), 'text': table_text})
            
            full_text = '\n\n'.join(text_content)
            
            # Create enhanced metadata
            metadata = DocumentMetadata(
                word_count=len(full_text.split()),
                language=self._detect_language(full_text)
            )
            
            # Extract comprehensive document properties
            try:
                core_props = doc.core_properties
                if core_props.author:
                    metadata.author = core_props.author
                if core_props.created:
                    metadata.created_date = core_props.created
                if core_props.modified:
                    metadata.modified_date = core_props.modified
                
                # Additional properties
                if hasattr(core_props, 'title') and core_props.title:
                    # Store title in a custom field if needed
                    pass
                if hasattr(core_props, 'subject') and core_props.subject:
                    # Store subject in a custom field if needed
                    pass
            except Exception as e:
                logger.warning(f"Could not extract document properties: {e}")
            
            return full_text, metadata
        
        except Exception as e:
            raise Exception(f"DOCX extraction failed: {str(e)}")
    
    def _is_likely_header(self, text: str) -> bool:
        """Determine if text is likely a header based on patterns"""
        if not text or len(text) > 100:  # Headers are usually short
            return False
        
        # Check against header patterns
        for pattern in self.structure_patterns['header']:
            if re.match(pattern, text.strip()):
                return True
        
        # Additional heuristics
        # All caps and short
        if text.isupper() and len(text.split()) <= 5:
            return True
        
        # Ends with colon and short
        if text.endswith(':') and len(text.split()) <= 4:
            return True
        
        # Common header words
        header_words = ['experience', 'education', 'skills', 'summary', 'objective', 'contact', 'projects', 'certifications', 'achievements', 'awards', 'publications', 'references']
        if any(word in text.lower() for word in header_words) and len(text.split()) <= 3:
            return True
        
        return False
    
    async def _extract_txt_text(self, file_path: str) -> Tuple[str, DocumentMetadata]:
        """Extract text from TXT file"""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
                content = await file.read()
            
            # Create metadata
            file_stat = os.stat(file_path)
            metadata = DocumentMetadata(
                word_count=len(content.split()),
                language='en',
                created_date=file_stat.st_ctime,
                modified_date=file_stat.st_mtime
            )
            
            return content, metadata
        
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                async with aiofiles.open(file_path, 'r', encoding='latin-1') as file:
                    content = await file.read()
                
                file_stat = os.stat(file_path)
                metadata = DocumentMetadata(
                    word_count=len(content.split()),
                    language='en',
                    created_date=file_stat.st_ctime,
                    modified_date=file_stat.st_mtime
                )
                
                return content, metadata
            except Exception as e:
                raise Exception(f"TXT extraction failed: {str(e)}")
        
        except Exception as e:
            raise Exception(f"TXT extraction failed: {str(e)}")
    
    def extract_entities(self, text: str) -> List[ExtractedEntity]:
        """Extract entities from text using advanced NLP techniques"""
        entities = []
        
        # First pass: Regex-based extraction
        regex_entities = self._extract_entities_regex(text)
        entities.extend(regex_entities)
        
        # Second pass: NLP-based extraction (if spaCy is available)
        if nlp:
            nlp_entities = self._extract_entities_nlp(text)
            entities.extend(nlp_entities)
        
        # Third pass: NLTK-based extraction
        nltk_entities = self._extract_entities_nltk(text)
        entities.extend(nltk_entities)
        
        # Fourth pass: Context-aware extraction
        context_entities = self._extract_entities_contextual(text)
        entities.extend(context_entities)
        
        # Remove duplicates and overlapping entities
        entities = self._deduplicate_entities(entities)
        
        # Post-process and validate entities
        entities = self._validate_and_enhance_entities(entities, text)
        
        return entities
    
    def _extract_entities_regex(self, text: str) -> List[ExtractedEntity]:
        """Extract entities using regex patterns"""
        entities = []
        
        for entity_type, patterns in self.entity_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                
                for match in matches:
                    confidence = self._calculate_entity_confidence(entity_type, match.group(), pattern)
                    
                    entity = ExtractedEntity(
                        type=entity_type,
                        value=match.group().strip(),
                        confidence=confidence,
                        start_index=match.start(),
                        end_index=match.end()
                    )
                    entities.append(entity)
        
        return entities
    
    def _extract_entities_nlp(self, text: str) -> List[ExtractedEntity]:
        """Extract entities using spaCy NLP"""
        entities = []
        
        try:
            doc = nlp(text)
            
            for ent in doc.ents:
                entity_type = self._map_spacy_label_to_entity_type(ent.label_)
                if entity_type:
                    confidence = self._calculate_nlp_confidence(ent)
                    
                    entity = ExtractedEntity(
                        type=entity_type,
                        value=ent.text.strip(),
                        confidence=confidence,
                        start_index=ent.start_char,
                        end_index=ent.end_char
                    )
                    entities.append(entity)
        
        except Exception as e:
            logger.warning(f"spaCy entity extraction failed: {e}")
        
        return entities
    
    def _extract_entities_nltk(self, text: str) -> List[ExtractedEntity]:
        """Extract entities using NLTK"""
        entities = []
        
        try:
            # Tokenize and tag
            tokens = word_tokenize(text)
            pos_tags = pos_tag(tokens)
            
            # Named entity recognition
            tree = ne_chunk(pos_tags)
            
            current_pos = 0
            for subtree in tree:
                if hasattr(subtree, 'label'):
                    # This is a named entity
                    entity_text = ' '.join([token for token, pos in subtree.leaves()])
                    entity_type = self._map_nltk_label_to_entity_type(subtree.label())
                    
                    if entity_type:
                        # Find the position in the original text
                        start_pos = text.find(entity_text, current_pos)
                        if start_pos != -1:
                            end_pos = start_pos + len(entity_text)
                            
                            entity = ExtractedEntity(
                                type=entity_type,
                                value=entity_text.strip(),
                                confidence=0.7,  # Default confidence for NLTK
                                start_index=start_pos,
                                end_index=end_pos
                            )
                            entities.append(entity)
                            current_pos = end_pos
        
        except Exception as e:
            logger.warning(f"NLTK entity extraction failed: {e}")
        
        return entities
    
    def _extract_entities_contextual(self, text: str) -> List[ExtractedEntity]:
        """Extract entities using contextual analysis"""
        entities = []
        
        # Look for entities in specific contexts
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            
            # Experience section context
            if any(keyword in line_lower for keyword in ['experience', 'work history', 'employment', 'career']):
                # Look for companies and roles in following lines
                for j in range(i + 1, min(i + 10, len(lines))):
                    next_line = lines[j].strip()
                    if next_line and not self._is_likely_header(next_line):
                        # Extract potential companies and roles from this line
                        contextual_entities = self._extract_from_experience_line(next_line, j)
                        entities.extend(contextual_entities)
            
            # Skills section context
            elif any(keyword in line_lower for keyword in ['skills', 'technical', 'competencies', 'technologies']):
                # Look for technologies in following lines
                for j in range(i + 1, min(i + 5, len(lines))):
                    next_line = lines[j].strip()
                    if next_line and not self._is_likely_header(next_line):
                        tech_entities = self._extract_technologies_from_line(next_line, j)
                        entities.extend(tech_entities)
        
        return entities
    
    def _extract_from_experience_line(self, line: str, line_number: int) -> List[ExtractedEntity]:
        """Extract companies and roles from an experience line"""
        entities = []
        
        # Common patterns for experience entries
        # "Software Engineer at Google Inc. (2020-2023)"
        # "Senior Developer | Microsoft Corporation | 2019-2021"
        
        # Pattern 1: Role at Company
        pattern1 = r'([A-Z][a-zA-Z\s]+(?:Engineer|Developer|Manager|Director|Analyst|Consultant|Specialist|Architect|Scientist))\s+(?:at|@)\s+([A-Z][a-zA-Z\s&\.,]+(?:Inc|LLC|Corp|Corporation|Ltd|Limited|Co\.|Company)?)'
        matches1 = re.finditer(pattern1, line, re.IGNORECASE)
        
        for match in matches1:
            role = match.group(1).strip()
            company = match.group(2).strip()
            
            # Add role entity
            entities.append(ExtractedEntity(
                type=EntityType.ROLE,
                value=role,
                confidence=0.85,
                start_index=match.start(1),
                end_index=match.end(1)
            ))
            
            # Add company entity
            entities.append(ExtractedEntity(
                type=EntityType.COMPANY,
                value=company,
                confidence=0.85,
                start_index=match.start(2),
                end_index=match.end(2)
            ))
        
        return entities
    
    def _extract_technologies_from_line(self, line: str, line_number: int) -> List[ExtractedEntity]:
        """Extract technologies from a skills line"""
        entities = []
        
        # Split by common delimiters
        tech_candidates = re.split(r'[,;|•\n]', line)
        
        for candidate in tech_candidates:
            candidate = candidate.strip()
            if candidate and len(candidate) > 1:
                # Check if it matches known technology patterns
                for pattern in self.entity_patterns[EntityType.TECHNOLOGY]:
                    if re.search(pattern, candidate, re.IGNORECASE):
                        # Find position in original line
                        start_pos = line.find(candidate)
                        if start_pos != -1:
                            entities.append(ExtractedEntity(
                                type=EntityType.TECHNOLOGY,
                                value=candidate,
                                confidence=0.8,
                                start_index=start_pos,
                                end_index=start_pos + len(candidate)
                            ))
                        break
        
        return entities
    
    def _map_spacy_label_to_entity_type(self, spacy_label: str) -> Optional[EntityType]:
        """Map spaCy entity labels to our entity types"""
        mapping = {
            'ORG': EntityType.COMPANY,
            'PERSON': None,  # We don't track person names for privacy
            'GPE': EntityType.LOCATION,  # Geopolitical entity
            'LOC': EntityType.LOCATION,
            'DATE': EntityType.DATE,
            'TIME': EntityType.DATE,
            'PRODUCT': EntityType.TECHNOLOGY,
            'WORK_OF_ART': None,
            'EVENT': None,
            'FAC': EntityType.LOCATION,  # Facility
            'LANGUAGE': EntityType.SKILL,
            'LAW': None,
            'MONEY': None,
            'NORP': None,  # Nationalities, religious groups
            'ORDINAL': None,
            'PERCENT': None,
            'QUANTITY': None,
            'CARDINAL': None
        }
        
        return mapping.get(spacy_label)
    
    def _map_nltk_label_to_entity_type(self, nltk_label: str) -> Optional[EntityType]:
        """Map NLTK entity labels to our entity types"""
        mapping = {
            'ORGANIZATION': EntityType.COMPANY,
            'PERSON': None,  # We don't track person names for privacy
            'LOCATION': EntityType.LOCATION,
            'GPE': EntityType.LOCATION,  # Geopolitical entity
            'FACILITY': EntityType.LOCATION,
            'GSP': EntityType.LOCATION  # Geo-socio-political entity
        }
        
        return mapping.get(nltk_label)
    
    def _calculate_nlp_confidence(self, entity) -> float:
        """Calculate confidence for NLP-extracted entities"""
        base_confidence = 0.8
        
        # Adjust based on entity characteristics
        if len(entity.text) < 3:
            base_confidence -= 0.2
        elif len(entity.text) > 50:
            base_confidence -= 0.1
        
        # Adjust based on entity label confidence if available
        if hasattr(entity, 'confidence'):
            base_confidence = (base_confidence + entity.confidence) / 2
        
        return min(max(base_confidence, 0.0), 1.0)
    
    def _validate_and_enhance_entities(self, entities: List[ExtractedEntity], text: str) -> List[ExtractedEntity]:
        """Validate and enhance extracted entities"""
        validated_entities = []
        
        for entity in entities:
            # Skip very short entities (likely false positives)
            if len(entity.value.strip()) < 2:
                continue
            
            # Skip entities that are mostly punctuation
            if len(re.sub(r'[^\w\s]', '', entity.value)) < 2:
                continue
            
            # Enhance confidence based on context
            enhanced_confidence = self._enhance_confidence_with_context(entity, text)
            entity.confidence = enhanced_confidence
            
            # Only keep entities with reasonable confidence
            if entity.confidence >= 0.3:
                validated_entities.append(entity)
        
        return validated_entities
    
    def _enhance_confidence_with_context(self, entity: ExtractedEntity, text: str) -> float:
        """Enhance entity confidence based on surrounding context"""
        confidence = entity.confidence
        
        # Get surrounding context
        start = max(0, entity.start_index - 50)
        end = min(len(text), entity.end_index + 50)
        context = text[start:end].lower()
        
        # Context-based confidence adjustments
        if entity.type == EntityType.COMPANY:
            if any(word in context for word in ['worked at', 'employed by', 'company', 'corporation', 'organization']):
                confidence += 0.1
        
        elif entity.type == EntityType.ROLE:
            if any(word in context for word in ['position', 'role', 'title', 'job', 'worked as', 'served as']):
                confidence += 0.1
        
        elif entity.type == EntityType.TECHNOLOGY:
            if any(word in context for word in ['programming', 'language', 'framework', 'technology', 'tool', 'platform', 'database']):
                confidence += 0.1
        
        elif entity.type == EntityType.EDUCATION:
            if any(word in context for word in ['university', 'college', 'degree', 'graduated', 'studied', 'education']):
                confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _calculate_entity_confidence(self, entity_type: EntityType, value: str, pattern: str) -> float:
        """Calculate confidence score for extracted entity"""
        base_confidence = 0.7
        
        # Adjust confidence based on entity type and value characteristics
        if entity_type == EntityType.COMPANY:
            if any(suffix in value.upper() for suffix in ['INC', 'LLC', 'CORP', 'LTD']):
                base_confidence = 0.9
            elif len(value.split()) > 1:
                base_confidence = 0.8
        
        elif entity_type == EntityType.ROLE:
            if any(word in value.upper() for word in ['SENIOR', 'LEAD', 'PRINCIPAL', 'DIRECTOR']):
                base_confidence = 0.9
            elif 'ENGINEER' in value.upper() or 'DEVELOPER' in value.upper():
                base_confidence = 0.85
        
        elif entity_type == EntityType.TECHNOLOGY:
            # Well-known technologies get higher confidence
            well_known = ['PYTHON', 'JAVASCRIPT', 'JAVA', 'REACT', 'AWS', 'DOCKER']
            if any(tech in value.upper() for tech in well_known):
                base_confidence = 0.95
        
        elif entity_type == EntityType.DATE:
            # More specific date formats get higher confidence
            if re.match(r'\d{4}-\d{2}-\d{2}', value):
                base_confidence = 0.95
            elif re.match(r'\w+\s+\d{4}', value):
                base_confidence = 0.9
        
        return min(base_confidence, 1.0)
    
    def _deduplicate_entities(self, entities: List[ExtractedEntity]) -> List[ExtractedEntity]:
        """Remove duplicate and overlapping entities"""
        if not entities:
            return entities
        
        # Sort by start index
        sorted_entities = sorted(entities, key=lambda x: x.start_index)
        
        deduplicated = []
        for entity in sorted_entities:
            # Check for overlaps with existing entities
            overlaps = False
            for existing in deduplicated:
                if (entity.start_index < existing.end_index and 
                    entity.end_index > existing.start_index):
                    # Keep the entity with higher confidence
                    if entity.confidence > existing.confidence:
                        deduplicated.remove(existing)
                        break
                    else:
                        overlaps = True
                        break
            
            if not overlaps:
                deduplicated.append(entity)
        
        return deduplicated
    
    def create_chunks(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[DocumentChunk]:
        """Split text into semantic chunks with configurable parameters"""
        if not text.strip():
            return []
        
        # First try semantic chunking
        semantic_chunks = self._create_semantic_chunks(text, chunk_size, overlap)
        
        if semantic_chunks and len(semantic_chunks) > 1:
            return semantic_chunks
        
        # Try sentence-based chunking
        sentence_chunks = self._create_sentence_chunks(text, chunk_size, overlap)
        
        if sentence_chunks and len(sentence_chunks) > 1:
            return sentence_chunks
        
        # Fallback to word-based chunking (original implementation)
        return self._create_word_chunks(text, chunk_size, overlap)
    
    def _create_semantic_chunks(self, text: str, chunk_size: int, overlap: int) -> List[DocumentChunk]:
        """Create chunks based on document structure and semantics"""
        chunks = []
        
        # Split text into sections first
        sections = self._identify_document_sections(text)
        
        if not sections:
            return []
        
        for section in sections:
            section_chunks = self._chunk_section(section, chunk_size, overlap)
            chunks.extend(section_chunks)
        
        return chunks
    
    def _identify_document_sections(self, text: str) -> List[Dict[str, Any]]:
        """Identify major sections in the document"""
        sections = []
        lines = text.split('\n')
        current_section = None
        current_content = []
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            if not line_stripped:
                if current_content:
                    current_content.append('')
                continue
            
            # Check if this line is a header
            is_header = self._is_likely_header(line_stripped)
            
            if is_header:
                # Save previous section
                if current_section and current_content:
                    sections.append({
                        'title': current_section,
                        'content': '\n'.join(current_content).strip(),
                        'start_line': len(sections),
                        'type': 'section'
                    })
                
                # Start new section
                current_section = line_stripped
                current_content = []
            else:
                current_content.append(line_stripped)
        
        # Add the last section
        if current_section and current_content:
            sections.append({
                'title': current_section,
                'content': '\n'.join(current_content).strip(),
                'start_line': len(sections),
                'type': 'section'
            })
        
        # If no sections found, treat entire text as one section
        if not sections:
            sections.append({
                'title': 'Document Content',
                'content': text.strip(),
                'start_line': 0,
                'type': 'document'
            })
        
        return sections
    
    def _chunk_section(self, section: Dict[str, Any], chunk_size: int, overlap: int) -> List[DocumentChunk]:
        """Chunk a single section intelligently"""
        chunks = []
        content = section['content']
        section_title = section['title']
        
        if not content:
            return chunks
        
        # Try to split by sentences first
        sentences = self._split_into_sentences(content)
        
        if not sentences:
            # Fallback to word-based chunking
            return self._create_word_chunks(content, chunk_size, overlap, section_title)
        
        current_chunk = []
        current_word_count = 0
        chunk_start_pos = 0
        
        for sentence in sentences:
            sentence_words = len(sentence.split())
            
            # If adding this sentence would exceed chunk size, create a chunk
            if current_word_count + sentence_words > chunk_size and current_chunk:
                chunk_text = ' '.join(current_chunk)
                chunk_end_pos = chunk_start_pos + len(chunk_text)
                
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    content=chunk_text,
                    start_index=chunk_start_pos,
                    end_index=chunk_end_pos,
                    metadata=ChunkMetadata(
                        section=section_title,
                        confidence=self._calculate_chunk_confidence(chunk_text, section_title),
                        relevance_score=self._calculate_chunk_relevance(chunk_text)
                    )
                )
                chunks.append(chunk)
                
                # Handle overlap - keep some sentences from previous chunk
                if overlap > 0 and len(current_chunk) > 1:
                    # Keep last sentence for overlap
                    overlap_sentences = [current_chunk[-1]]
                    current_chunk = overlap_sentences + [sentence]
                    current_word_count = sum(len(s.split()) for s in current_chunk)
                    chunk_start_pos = chunk_end_pos - len(overlap_sentences[0]) - 1
                else:
                    current_chunk = [sentence]
                    current_word_count = sentence_words
                    chunk_start_pos = chunk_end_pos + 1
            else:
                current_chunk.append(sentence)
                current_word_count += sentence_words
        
        # Add the last chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunk_end_pos = chunk_start_pos + len(chunk_text)
            
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                content=chunk_text,
                start_index=chunk_start_pos,
                end_index=chunk_end_pos,
                metadata=ChunkMetadata(
                    section=section_title,
                    confidence=self._calculate_chunk_confidence(chunk_text, section_title),
                    relevance_score=self._calculate_chunk_relevance(chunk_text)
                )
            )
            chunks.append(chunk)
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences using NLTK"""
        try:
            sentences = sent_tokenize(text)
            # Filter out very short sentences (likely artifacts)
            return [s.strip() for s in sentences if len(s.strip()) > 10]
        except:
            # Fallback to simple splitting
            sentences = re.split(r'[.!?]+', text)
            return [s.strip() for s in sentences if len(s.strip()) > 10]
    
    def _create_sentence_chunks(self, text: str, chunk_size: int, overlap: int) -> List[DocumentChunk]:
        """Create chunks based on sentences when semantic chunking fails"""
        chunks = []
        sentences = self._split_into_sentences(text)
        
        if not sentences:
            return self._create_word_chunks(text, chunk_size, overlap)
        
        current_chunk = []
        current_word_count = 0
        char_position = 0
        
        for sentence in sentences:
            sentence_words = len(sentence.split())
            
            if current_word_count + sentence_words > chunk_size and current_chunk:
                # Create chunk
                chunk_text = ' '.join(current_chunk)
                
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    content=chunk_text,
                    start_index=char_position,
                    end_index=char_position + len(chunk_text),
                    metadata=ChunkMetadata(
                        section=self._detect_section(chunk_text),
                        confidence=self._calculate_chunk_confidence(chunk_text),
                        relevance_score=self._calculate_chunk_relevance(chunk_text)
                    )
                )
                chunks.append(chunk)
                
                # Handle overlap - keep last sentence
                if overlap > 0 and len(current_chunk) > 1:
                    current_chunk = [current_chunk[-1]] + [sentence]
                else:
                    current_chunk = [sentence]
                
                current_word_count = sum(len(s.split()) for s in current_chunk)
                char_position += len(chunk_text) + 1
            else:
                current_chunk.append(sentence)
                current_word_count += sentence_words
        
        # Add final chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                content=chunk_text,
                start_index=char_position,
                end_index=char_position + len(chunk_text),
                metadata=ChunkMetadata(
                    section=self._detect_section(chunk_text),
                    confidence=self._calculate_chunk_confidence(chunk_text),
                    relevance_score=self._calculate_chunk_relevance(chunk_text)
                )
            )
            chunks.append(chunk)
        
        return chunks
    
    def _create_word_chunks(self, text: str, chunk_size: int, overlap: int, section: str = None) -> List[DocumentChunk]:
        """Fallback word-based chunking"""
        chunks = []
        words = text.split()
        
        if len(words) <= chunk_size:
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                content=text,
                start_index=0,
                end_index=len(text),
                metadata=ChunkMetadata(
                    section=section or self._detect_section(text),
                    confidence=1.0,
                    relevance_score=self._calculate_chunk_relevance(text)
                )
            )
            chunks.append(chunk)
            return chunks
        
        start_idx = 0
        char_position = 0
        
        while start_idx < len(words):
            end_idx = min(start_idx + chunk_size, len(words))
            chunk_words = words[start_idx:end_idx]
            chunk_text = ' '.join(chunk_words)
            
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                content=chunk_text,
                start_index=char_position,
                end_index=char_position + len(chunk_text),
                metadata=ChunkMetadata(
                    section=section or self._detect_section(chunk_text),
                    confidence=0.8,
                    relevance_score=self._calculate_chunk_relevance(chunk_text)
                )
            )
            chunks.append(chunk)
            
            char_position += len(chunk_text) + 1
            
            # Move to next chunk with overlap
            if end_idx >= len(words):
                break
            start_idx = max(start_idx + 1, end_idx - overlap)
        
        return chunks
    
    def _calculate_chunk_confidence(self, chunk_text: str, section: str = None) -> float:
        """Calculate confidence score for a chunk"""
        base_confidence = 0.8
        
        # Adjust based on chunk characteristics
        word_count = len(chunk_text.split())
        
        # Penalize very short or very long chunks
        if word_count < 10:
            base_confidence -= 0.2
        elif word_count > 1000:
            base_confidence -= 0.1
        
        # Boost confidence if chunk has clear structure
        if any(pattern in chunk_text.lower() for pattern in ['experience', 'education', 'skills', 'projects']):
            base_confidence += 0.1
        
        # Boost confidence if chunk contains entities
        entities = self._extract_entities_regex(chunk_text)
        if entities:
            base_confidence += min(0.1, len(entities) * 0.02)
        
        return min(max(base_confidence, 0.0), 1.0)
    
    def _calculate_chunk_relevance(self, chunk_text: str) -> float:
        """Calculate relevance score for a chunk"""
        # Simple relevance based on content density and entity presence
        word_count = len(chunk_text.split())
        
        if word_count == 0:
            return 0.0
        
        # Count meaningful words (not stopwords)
        meaningful_words = [word for word in chunk_text.lower().split() 
                          if word not in self.stop_words and len(word) > 2]
        
        density_score = len(meaningful_words) / word_count
        
        # Boost for professional keywords
        professional_keywords = ['experience', 'skills', 'education', 'project', 'development', 'management', 'analysis', 'design', 'implementation']
        keyword_score = sum(1 for keyword in professional_keywords if keyword in chunk_text.lower()) / len(professional_keywords)
        
        relevance = (density_score * 0.7) + (keyword_score * 0.3)
        
        return min(max(relevance, 0.0), 1.0)
    
    def analyze_document_structure(self, text: str) -> Dict[str, Any]:
        """Analyze document structure and return detailed information"""
        structure_analysis = {
            'sections': [],
            'headers': [],
            'lists': [],
            'contact_info': [],
            'tables': [],
            'metadata': {
                'total_lines': 0,
                'total_paragraphs': 0,
                'estimated_reading_time': 0,
                'document_type': 'unknown',
                'structure_quality': 0.0
            }
        }
        
        lines = text.split('\n')
        structure_analysis['metadata']['total_lines'] = len(lines)
        
        current_section = None
        paragraph_count = 0
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            if not line_stripped:
                continue
            
            # Analyze line type
            line_analysis = self._analyze_line_type(line_stripped)
            
            if line_analysis['type'] == 'header':
                header_info = {
                    'text': line_stripped,
                    'line_number': i + 1,
                    'level': line_analysis.get('level', 1),
                    'section_type': self._classify_section_type(line_stripped)
                }
                structure_analysis['headers'].append(header_info)
                
                # Update current section
                if current_section:
                    current_section['end_line'] = i
                
                current_section = {
                    'title': line_stripped,
                    'start_line': i + 1,
                    'type': header_info['section_type'],
                    'content_lines': []
                }
                structure_analysis['sections'].append(current_section)
            
            elif line_analysis['type'] == 'list_item':
                list_info = {
                    'text': line_stripped,
                    'line_number': i + 1,
                    'list_type': line_analysis.get('list_type', 'bullet'),
                    'section': current_section['title'] if current_section else 'Unknown'
                }
                structure_analysis['lists'].append(list_info)
                
                if current_section:
                    current_section['content_lines'].append(i + 1)
            
            elif line_analysis['type'] == 'contact_info':
                contact_info = {
                    'text': line_stripped,
                    'line_number': i + 1,
                    'contact_type': line_analysis.get('contact_type', 'unknown'),
                    'extracted_value': line_analysis.get('value', line_stripped)
                }
                structure_analysis['contact_info'].append(contact_info)
                
                if current_section:
                    current_section['content_lines'].append(i + 1)
            
            elif line_analysis['type'] == 'paragraph':
                paragraph_count += 1
                if current_section:
                    current_section['content_lines'].append(i + 1)
        
        # Finalize last section
        if current_section:
            current_section['end_line'] = len(lines)
        
        # Calculate metadata
        structure_analysis['metadata']['total_paragraphs'] = paragraph_count
        structure_analysis['metadata']['estimated_reading_time'] = self._estimate_reading_time(text)
        structure_analysis['metadata']['document_type'] = self._classify_document_type(structure_analysis)
        structure_analysis['metadata']['structure_quality'] = self._assess_structure_quality(structure_analysis)
        
        return structure_analysis
    
    def _analyze_line_type(self, line: str) -> Dict[str, Any]:
        """Analyze what type of content a line contains"""
        line_info = {'type': 'paragraph'}
        
        # Check for headers
        if self._is_likely_header(line):
            line_info['type'] = 'header'
            line_info['level'] = self._determine_header_level(line)
        
        # Check for list items
        elif self._is_list_item(line):
            line_info['type'] = 'list_item'
            line_info['list_type'] = self._determine_list_type(line)
        
        # Check for contact information
        elif self._contains_contact_info(line):
            line_info['type'] = 'contact_info'
            contact_type, value = self._extract_contact_info(line)
            line_info['contact_type'] = contact_type
            line_info['value'] = value
        
        # Check for table-like content
        elif self._is_table_row(line):
            line_info['type'] = 'table_row'
            line_info['columns'] = self._parse_table_columns(line)
        
        return line_info
    
    def _is_list_item(self, line: str) -> bool:
        """Check if line is a list item"""
        for pattern in self.structure_patterns['list_item']:
            if re.match(pattern, line):
                return True
        return False
    
    def _determine_list_type(self, line: str) -> str:
        """Determine the type of list item"""
        if re.match(r'^\s*[-•*]\s+', line):
            return 'bullet'
        elif re.match(r'^\s*\d+\.\s+', line):
            return 'numbered'
        elif re.match(r'^\s*[a-zA-Z]\.\s+', line):
            return 'lettered'
        elif re.match(r'^\s*[ivxlcdm]+\.\s+', line):
            return 'roman'
        elif re.match(r'^\s*\([a-zA-Z0-9]+\)\s+', line):
            return 'parenthetical'
        return 'unknown'
    
    def _contains_contact_info(self, line: str) -> bool:
        """Check if line contains contact information"""
        for pattern in self.structure_patterns['contact_info']:
            if re.search(pattern, line, re.IGNORECASE):
                return True
        return False
    
    def _extract_contact_info(self, line: str) -> Tuple[str, str]:
        """Extract contact information from line"""
        # Email
        email_match = re.search(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', line)
        if email_match:
            return 'email', email_match.group()
        
        # Phone
        phone_match = re.search(r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b', line)
        if phone_match:
            return 'phone', phone_match.group()
        
        # URL
        url_match = re.search(r'\bhttps?://[^\s]+\b', line)
        if url_match:
            return 'url', url_match.group()
        
        # LinkedIn
        linkedin_match = re.search(r'\blinkedin\.com/in/[^\s]+\b', line, re.IGNORECASE)
        if linkedin_match:
            return 'linkedin', linkedin_match.group()
        
        # GitHub
        github_match = re.search(r'\bgithub\.com/[^\s]+\b', line, re.IGNORECASE)
        if github_match:
            return 'github', github_match.group()
        
        return 'unknown', line
    
    def _is_table_row(self, line: str) -> bool:
        """Check if line appears to be a table row"""
        # Look for multiple separators that might indicate columns
        separators = ['|', '\t', '  ', ' - ', ' : ']
        
        for sep in separators:
            if line.count(sep) >= 2:  # At least 2 separators = 3 columns
                return True
        
        return False
    
    def _parse_table_columns(self, line: str) -> List[str]:
        """Parse table columns from a line"""
        # Try different separators
        for sep in ['|', '\t', ' - ', ' : ']:
            if sep in line:
                columns = [col.strip() for col in line.split(sep)]
                if len(columns) >= 2:
                    return columns
        
        # Fallback: split on multiple spaces
        columns = re.split(r'\s{2,}', line)
        return [col.strip() for col in columns if col.strip()]
    
    def _determine_header_level(self, line: str) -> int:
        """Determine header level (1-6, like HTML)"""
        # All caps = level 1
        if line.isupper() and len(line.split()) <= 4:
            return 1
        
        # Numbered headers
        if re.match(r'^\d+\.\s+', line):
            return 2
        
        # Title case with colon
        if line.endswith(':') and len(line.split()) <= 4:
            return 2
        
        # Mixed case, short
        if len(line.split()) <= 3:
            return 3
        
        return 4
    
    def _classify_section_type(self, header_text: str) -> str:
        """Classify the type of section based on header text"""
        header_lower = header_text.lower()
        
        section_keywords = {
            'contact': ['contact', 'personal information', 'details'],
            'summary': ['summary', 'objective', 'profile', 'about', 'overview'],
            'experience': ['experience', 'work history', 'employment', 'career', 'professional experience'],
            'education': ['education', 'academic', 'qualifications', 'degrees'],
            'skills': ['skills', 'technical skills', 'competencies', 'technologies', 'expertise'],
            'projects': ['projects', 'portfolio', 'work samples'],
            'certifications': ['certifications', 'certificates', 'licenses'],
            'achievements': ['achievements', 'awards', 'honors', 'accomplishments'],
            'publications': ['publications', 'papers', 'articles'],
            'references': ['references', 'recommendations']
        }
        
        for section_type, keywords in section_keywords.items():
            if any(keyword in header_lower for keyword in keywords):
                return section_type
        
        return 'other'
    
    def _estimate_reading_time(self, text: str) -> int:
        """Estimate reading time in minutes (assuming 200 words per minute)"""
        word_count = len(text.split())
        return max(1, round(word_count / 200))
    
    def _classify_document_type(self, structure_analysis: Dict[str, Any]) -> str:
        """Classify document type based on structure analysis"""
        sections = structure_analysis['sections']
        section_types = [section.get('type', 'other') for section in sections]
        
        # Resume indicators
        resume_sections = {'experience', 'education', 'skills', 'contact'}
        if len(set(section_types) & resume_sections) >= 3:
            return 'resume'
        
        # Cover letter indicators
        if len(sections) <= 3 and any('summary' in s.get('type', '') for s in sections):
            return 'cover_letter'
        
        # Academic/research document
        academic_sections = {'publications', 'research', 'education'}
        if len(set(section_types) & academic_sections) >= 2:
            return 'academic_cv'
        
        return 'general_document'
    
    def _assess_structure_quality(self, structure_analysis: Dict[str, Any]) -> float:
        """Assess the quality of document structure (0.0 to 1.0)"""
        score = 0.0
        
        # Points for having clear sections
        if len(structure_analysis['sections']) >= 3:
            score += 0.3
        
        # Points for having headers
        if len(structure_analysis['headers']) >= 2:
            score += 0.2
        
        # Points for having contact information
        if structure_analysis['contact_info']:
            score += 0.2
        
        # Points for having lists (shows organization)
        if len(structure_analysis['lists']) >= 2:
            score += 0.1
        
        # Points for reasonable document length
        total_lines = structure_analysis['metadata']['total_lines']
        if 20 <= total_lines <= 200:  # Reasonable resume length
            score += 0.2
        
        return min(score, 1.0)
    
    def _detect_section(self, text: str) -> Optional[str]:
        """Detect document section based on content"""
        text_lower = text.lower()
        
        # Enhanced section detection with more keywords
        section_patterns = {
            'Contact': ['contact', 'personal information', 'phone', 'email', 'address', 'linkedin', 'github'],
            'Summary': ['summary', 'objective', 'profile', 'about me', 'overview', 'professional summary'],
            'Experience': ['experience', 'work history', 'employment', 'career', 'professional experience', 'work experience'],
            'Education': ['education', 'academic', 'degree', 'university', 'college', 'school', 'qualifications'],
            'Skills': ['skills', 'technical skills', 'competencies', 'technologies', 'expertise', 'proficiencies'],
            'Projects': ['projects', 'portfolio', 'work samples', 'personal projects', 'side projects'],
            'Certifications': ['certifications', 'certificates', 'licenses', 'credentials'],
            'Achievements': ['achievements', 'awards', 'honors', 'accomplishments', 'recognition'],
            'Publications': ['publications', 'papers', 'articles', 'research', 'publications'],
            'References': ['references', 'recommendations', 'referees']
        }
        
        for section_name, keywords in section_patterns.items():
            if any(keyword in text_lower for keyword in keywords):
                return section_name
        
        return None
    
    async def process_document(
        self, 
        file_content: bytes, 
        filename: str,
        extract_entities: bool = True,
        generate_chunks: bool = True,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        analyze_structure: bool = True
    ) -> DocumentContent:
        """Process document with advanced analysis and return structured content"""
        processing_start_time = datetime.now()
        
        try:
            logger.info(f"Starting document processing for: {filename}")
            
            # Save file
            file_path = await self.save_file(file_content, filename)
            
            # Extract text and metadata
            raw_text, metadata = await self.extract_text(file_path)
            
            if not raw_text.strip():
                raise ValueError("No text content found in document")
            
            logger.info(f"Extracted {len(raw_text)} characters from {filename}")
            
            # Analyze document structure
            structure_analysis = None
            if analyze_structure:
                structure_analysis = self.analyze_document_structure(raw_text)
                logger.info(f"Identified {len(structure_analysis['sections'])} sections in document")
            
            # Extract entities with advanced techniques
            entities = []
            if extract_entities:
                entities = self.extract_entities(raw_text)
                logger.info(f"Extracted {len(entities)} entities from document")
                
                # Log entity distribution
                entity_counts = Counter(entity.type for entity in entities)
                for entity_type, count in entity_counts.items():
                    logger.debug(f"Found {count} {entity_type} entities")
            
            # Create semantic chunks
            chunks = []
            if generate_chunks:
                chunks = self.create_chunks(raw_text, chunk_size, chunk_overlap)
                logger.info(f"Created {len(chunks)} chunks from document")
                
                # Calculate average chunk confidence
                if chunks:
                    avg_confidence = sum(chunk.metadata.confidence for chunk in chunks) / len(chunks)
                    logger.debug(f"Average chunk confidence: {avg_confidence:.2f}")
            
            # Generate enhanced summary
            summary = self._generate_enhanced_summary(raw_text, entities, structure_analysis)
            
            # Calculate processing metrics
            processing_time = (datetime.now() - processing_start_time).total_seconds()
            logger.info(f"Document processing completed in {processing_time:.2f} seconds")
            
            # Clean up temporary file
            try:
                os.remove(file_path)
            except Exception as e:
                logger.warning(f"Could not remove temporary file {file_path}: {e}")
            
            # Create enhanced document content
            document_content = DocumentContent(
                raw_text=raw_text,
                extracted_entities=entities,
                chunks=chunks,
                summary=summary
            )
            
            # Add processing metadata (if we extend the model)
            # This could include structure_analysis, processing_time, etc.
            
            return document_content
        
        except Exception as e:
            logger.error(f"Document processing failed for {filename}: {str(e)}")
            raise Exception(f"Document processing failed: {str(e)}")
    
    def _generate_enhanced_summary(
        self, 
        text: str, 
        entities: List[ExtractedEntity] = None, 
        structure_analysis: Dict[str, Any] = None
    ) -> str:
        """Generate an enhanced summary using extracted entities and structure"""
        if not text.strip():
            return ""
        
        # Start with basic summary
        basic_summary = self._generate_basic_summary(text, max_length=150)
        
        # Enhance with entity information
        if entities:
            # Group entities by type
            entity_groups = defaultdict(list)
            for entity in entities:
                if entity.confidence >= 0.7:  # Only high-confidence entities
                    entity_groups[entity.type].append(entity.value)
            
            # Add entity-based insights
            insights = []
            
            if EntityType.COMPANY in entity_groups:
                companies = list(set(entity_groups[EntityType.COMPANY]))[:3]  # Top 3 unique companies
                insights.append(f"Experience with: {', '.join(companies)}")
            
            if EntityType.TECHNOLOGY in entity_groups:
                technologies = list(set(entity_groups[EntityType.TECHNOLOGY]))[:5]  # Top 5 unique technologies
                insights.append(f"Technologies: {', '.join(technologies)}")
            
            if EntityType.ROLE in entity_groups:
                roles = list(set(entity_groups[EntityType.ROLE]))[:2]  # Top 2 unique roles
                insights.append(f"Roles: {', '.join(roles)}")
            
            if insights:
                enhanced_summary = f"{basic_summary}\n\nKey highlights: {' | '.join(insights)}"
                return enhanced_summary
        
        return basic_summary
    
    def get_processing_statistics(self, document_content: DocumentContent) -> Dict[str, Any]:
        """Get detailed processing statistics for a document"""
        stats = {
            'text_stats': {
                'character_count': len(document_content.raw_text),
                'word_count': len(document_content.raw_text.split()),
                'line_count': len(document_content.raw_text.split('\n')),
                'paragraph_count': len([p for p in document_content.raw_text.split('\n\n') if p.strip()])
            },
            'entity_stats': {
                'total_entities': len(document_content.extracted_entities),
                'entity_distribution': {},
                'high_confidence_entities': 0,
                'average_confidence': 0.0
            },
            'chunk_stats': {
                'total_chunks': len(document_content.chunks),
                'average_chunk_size': 0,
                'average_confidence': 0.0,
                'sections_identified': set()
            }
        }
        
        # Calculate entity statistics
        if document_content.extracted_entities:
            entity_counts = Counter(entity.type for entity in document_content.extracted_entities)
            stats['entity_stats']['entity_distribution'] = dict(entity_counts)
            
            confidences = [entity.confidence for entity in document_content.extracted_entities]
            stats['entity_stats']['average_confidence'] = sum(confidences) / len(confidences)
            stats['entity_stats']['high_confidence_entities'] = sum(1 for c in confidences if c >= 0.8)
        
        # Calculate chunk statistics
        if document_content.chunks:
            chunk_sizes = [len(chunk.content.split()) for chunk in document_content.chunks]
            stats['chunk_stats']['average_chunk_size'] = sum(chunk_sizes) / len(chunk_sizes)
            
            chunk_confidences = [chunk.metadata.confidence for chunk in document_content.chunks]
            stats['chunk_stats']['average_confidence'] = sum(chunk_confidences) / len(chunk_confidences)
            
            sections = {chunk.metadata.section for chunk in document_content.chunks if chunk.metadata.section}
            stats['chunk_stats']['sections_identified'] = list(sections)
        
        return stats
    
    def _generate_basic_summary(self, text: str, max_length: int = 200) -> str:
        """Generate a basic summary of the document"""
        if not text.strip():
            return ""
        
        # Clean the text first
        cleaned_text = self._clean_extracted_text(text)
        
        # Simple extractive summary - take first few sentences
        sentences = re.split(r'[.!?]+', cleaned_text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
        
        if not sentences:
            # Fallback: take first part of text
            if len(cleaned_text) > max_length:
                return cleaned_text[:max_length] + "..."
            else:
                return cleaned_text
        
        summary = ""
        for sentence in sentences[:3]:  # Take first 3 sentences
            if len(summary + sentence + ". ") > max_length:
                break
            summary += sentence + ". "
        
        # If no summary was built, use fallback
        if not summary.strip():
            if len(cleaned_text) > max_length:
                return cleaned_text[:max_length] + "..."
            else:
                return cleaned_text
        
        return summary.strip()
    
    async def process_document_with_embeddings(self, 
                                             file_path: str, 
                                             document_id: str,
                                             generate_embeddings: bool = True,
                                             chunk_size: int = 500,
                                             chunk_overlap: int = 50) -> DocumentContent:
        """
        Process document with full pipeline including embeddings and vector storage
        
        Args:
            file_path: Path to the document file
            document_id: Unique identifier for the document
            generate_embeddings: Whether to generate embeddings and store in vector DB
            chunk_size: Size of chunks for semantic chunking
            chunk_overlap: Overlap between chunks
            
        Returns:
            DocumentContent with chunks and embeddings
        """
        try:
            # Extract text and metadata
            raw_text, metadata = await self.extract_text(file_path)
            
            # Extract entities
            entities = self.extract_entities(raw_text)
            
            # Create semantic chunks with embeddings
            chunks = []
            if generate_embeddings:
                # Update chunker settings if provided
                if chunk_size != self.semantic_chunker.chunk_size or chunk_overlap != self.semantic_chunker.chunk_overlap:
                    self.semantic_chunker.update_chunk_settings(
                        chunk_size=chunk_size,
                        chunk_overlap=chunk_overlap
                    )
                
                # Create chunks with embeddings
                chunks = self.semantic_chunker.create_chunks(
                    text=raw_text,
                    document_id=document_id,
                    metadata={'document_metadata': metadata.model_dump() if metadata else None}
                )
                
                # Add chunks to vector database
                added_count = self.semantic_chunker.add_chunks_to_database(chunks)
                logger.info(f"Added {added_count}/{len(chunks)} chunks to vector database for document {document_id}")
            else:
                # Create basic chunks without embeddings
                chunks = self._create_basic_chunks(raw_text, document_id)
            
            # Generate summary
            summary = self._generate_enhanced_summary(raw_text, entities)
            
            # Create document content
            content = DocumentContent(
                raw_text=raw_text,
                extracted_entities=entities,
                chunks=chunks,
                summary=summary
            )
            
            logger.info(f"Successfully processed document {document_id} with {len(chunks)} chunks and {len(entities)} entities")
            return content
            
        except Exception as e:
            logger.error(f"Failed to process document {document_id}: {e}")
            raise
    
    def _create_basic_chunks(self, text: str, document_id: str) -> List[DocumentChunk]:
        """
        Create basic chunks without embeddings (fallback method)
        
        Args:
            text: Input text to chunk
            document_id: ID of the source document
            
        Returns:
            List of DocumentChunk objects without embeddings
        """
        chunks = []
        chunk_size = 500
        overlap = 50
        
        if len(text) <= chunk_size:
            # Single chunk
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                content=text,
                start_index=0,
                end_index=len(text),
                metadata=ChunkMetadata(confidence=0.8),
                embedding=None
            )
            chunks.append(chunk)
        else:
            # Multiple chunks with overlap
            start = 0
            chunk_num = 0
            
            while start < len(text):
                end = min(start + chunk_size, len(text))
                chunk_text = text[start:end]
                
                # Try to end at word boundary
                if end < len(text):
                    last_space = chunk_text.rfind(' ')
                    if last_space > chunk_size * 0.8:  # Only if we don't lose too much
                        end = start + last_space
                        chunk_text = text[start:end]
                
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    content=chunk_text.strip(),
                    start_index=start,
                    end_index=end,
                    metadata=ChunkMetadata(confidence=0.7),
                    embedding=None
                )
                chunks.append(chunk)
                
                # Move start position with overlap
                start = end - overlap
                chunk_num += 1
                
                # Safety check to prevent infinite loop
                if chunk_num > 100:
                    logger.warning(f"Too many chunks generated for document {document_id}, stopping at {chunk_num}")
                    break
        
        return chunks
    
    def search_similar_content(self, 
                             query: str, 
                             k: int = 10, 
                             min_score: float = 0.0,
                             document_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar content in the vector database
        
        Args:
            query: Search query text
            k: Number of results to return
            min_score: Minimum similarity score threshold
            document_ids: Optional list of document IDs to filter by
            
        Returns:
            List of search results with chunk information
        """
        try:
            # Perform vector search
            results = self.vector_db.search(query, k=k, min_score=min_score)
            
            # Format results
            formatted_results = []
            for chunk_id, score, metadata in results:
                result = {
                    'chunk_id': chunk_id,
                    'similarity_score': score,
                    'content': metadata.get('content', ''),
                    'metadata': metadata.get('metadata', {}),
                    'start_index': metadata.get('start_index', 0),
                    'end_index': metadata.get('end_index', 0)
                }
                
                # Filter by document IDs if specified
                if document_ids:
                    # This would require storing document_id in chunk metadata
                    # For now, we'll include all results
                    pass
                
                formatted_results.append(result)
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def get_vector_database_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector database
        
        Returns:
            Dictionary with database statistics
        """
        return self.vector_db.get_stats()
    
    def clear_vector_database(self) -> None:
        """Clear all data from the vector database"""
        try:
            self.vector_db.clear()
            logger.info("Cleared vector database")
        except Exception as e:
            logger.error(f"Failed to clear vector database: {e}")
            raise
    
    def save_vector_database(self) -> None:
        """Save vector database state to disk"""
        try:
            self.vector_db.save()
            logger.info("Saved vector database")
        except Exception as e:
            logger.error(f"Failed to save vector database: {e}")
            raise
    
    def update_chunking_settings(self, 
                                chunk_size: Optional[int] = None,
                                chunk_overlap: Optional[int] = None,
                                min_chunk_size: Optional[int] = None) -> None:
        """
        Update semantic chunking settings
        
        Args:
            chunk_size: New chunk size
            chunk_overlap: New chunk overlap
            min_chunk_size: New minimum chunk size
        """
        self.semantic_chunker.update_chunk_settings(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            min_chunk_size=min_chunk_size
        )
        logger.info("Updated chunking settings")


# Create global instance
document_processor = DocumentProcessor()