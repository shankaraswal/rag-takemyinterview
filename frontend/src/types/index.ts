// Core data models for RAG Interview Prep application

export interface CandidateProfile {
    id?: string;
    persona?: PersonaType;
    personalInfo: PersonalInfo;
    experience: ExperienceInfo;
    targetRole: TargetRoleInfo;
    skills: SkillsInfo;
    preferences: PreferencesInfo;
    createdAt?: string;
    updatedAt?: string;
}

export interface PersonalInfo {
    firstName: string;
    lastName: string;
    email: string;
    phone?: string;
    location?: string;
    linkedinUrl?: string;
    githubUrl?: string;
}

export interface ExperienceInfo {
    totalYears: number;
    currentRole?: string;
    currentCompany?: string;
    previousRoles: PreviousRole[];
    educationLevel: EducationLevel;
    certifications: string[];
}

export interface PreviousRole {
    title: string;
    company: string;
    duration: string;
    description?: string;
    technologies: string[];
}

export interface TargetRoleInfo {
    title: string;
    level: ExperienceLevel;
    industry?: string;
    companySize?: CompanySize;
    workMode: WorkMode;
    expectedSalary?: SalaryRange;
    preferredLocations: LocationPreference[];
}

export interface SkillsInfo {
    technical: TechnicalSkill[];
    soft: string[];
    languages: LanguageSkill[];
    frameworks: string[];
    tools: string[];
}

export interface TechnicalSkill {
    name: string;
    level: SkillLevel;
    yearsOfExperience: number;
}

export interface LanguageSkill {
    name: string;
    proficiency: LanguageProficiency;
}

export interface PreferencesInfo {
    interviewTypes: InterviewType[];
    focusAreas: string[];
    difficultyLevel: DifficultyLevel;
    questionCount: number;
    timeAllocation?: number; // minutes
}

// Document-related interfaces
export interface Document {
    id: string;
    name: string;
    type: DocumentType;
    category: DocumentCategory;
    size: number;
    uploadedAt: string;
    processedAt?: string;
    status: ProcessingStatus;
    content?: DocumentContent;
    metadata?: DocumentMetadata;
    tags: string[];
    annotations?: DocumentAnnotation[];
    thumbnailUrl?: string;
    previewUrl?: string;
}

export interface DocumentContent {
    rawText: string;
    extractedEntities: ExtractedEntity[];
    chunks: DocumentChunk[];
    summary?: string;
}

export interface DocumentChunk {
    id: string;
    content: string;
    startIndex: number;
    endIndex: number;
    metadata: ChunkMetadata;
    embedding?: number[];
}

export interface ChunkMetadata {
    section?: string;
    pageNumber?: number;
    confidence: number;
    relevanceScore?: number;
}

export interface ExtractedEntity {
    type: EntityType;
    value: string;
    confidence: number;
    startIndex: number;
    endIndex: number;
}

export interface DocumentMetadata {
    author?: string;
    createdDate?: string;
    modifiedDate?: string;
    pageCount?: number;
    wordCount?: number;
    language?: string;
}

// Question-related interfaces
export interface Question {
    id: string;
    category: QuestionCategory;
    type: QuestionType;
    difficulty: DifficultyLevel;
    content: string;
    context?: string;
    rationale?: string;
    suggestedAnswer?: string;
    timeAllocation?: number; // minutes
    tags: string[];
    relevanceScore: number;
    generatedAt: string;
}

export interface QuestionSet {
    id: string;
    profileId: string;
    questions: Question[];
    metadata: QuestionSetMetadata;
    createdAt: string;
}

export interface QuestionSetMetadata {
    totalQuestions: number;
    categoryCounts: Record<QuestionCategory, number>;
    averageDifficulty: number;
    estimatedDuration: number; // minutes
    focusAreas: string[];
}

// Enums and types
export enum EducationLevel {
    HIGH_SCHOOL = 'high_school',
    ASSOCIATE = 'associate',
    BACHELOR = 'bachelor',
    MASTER = 'master',
    PHD = 'phd',
    BOOTCAMP = 'bootcamp',
    SELF_TAUGHT = 'self_taught'
}

export enum ExperienceLevel {
    ENTRY = 'entry',
    JUNIOR = 'junior',
    MID = 'mid',
    SENIOR = 'senior',
    LEAD = 'lead',
    PRINCIPAL = 'principal',
    EXECUTIVE = 'executive'
}

export enum CompanySize {
    STARTUP = 'startup',
    SMALL = 'small',
    MEDIUM = 'medium',
    LARGE = 'large',
    ENTERPRISE = 'enterprise'
}

export enum WorkMode {
    REMOTE = 'remote',
    HYBRID = 'hybrid',
    ONSITE = 'onsite'
}

export enum SkillLevel {
    BEGINNER = 'beginner',
    INTERMEDIATE = 'intermediate',
    ADVANCED = 'advanced',
    EXPERT = 'expert'
}

export enum LanguageProficiency {
    BASIC = 'basic',
    CONVERSATIONAL = 'conversational',
    FLUENT = 'fluent',
    NATIVE = 'native'
}

export enum InterviewType {
    TECHNICAL = 'technical',
    BEHAVIORAL = 'behavioral',
    SYSTEM_DESIGN = 'system_design',
    CODING = 'coding',
    CASE_STUDY = 'case_study'
}

export enum DifficultyLevel {
    EASY = 'easy',
    MEDIUM = 'medium',
    HARD = 'hard'
}

export enum DocumentType {
    RESUME = 'resume',
    COVER_LETTER = 'cover_letter',
    PORTFOLIO = 'portfolio',
    TRANSCRIPT = 'transcript',
    CERTIFICATE = 'certificate',
    REFERENCE_LETTER = 'reference_letter',
    WORK_SAMPLE = 'work_sample',
    PROJECT_DOCUMENTATION = 'project_documentation',
    RESEARCH_PAPER = 'research_paper',
    PRESENTATION = 'presentation',
    IMAGE = 'image',
    OTHER = 'other'
}

export enum ProcessingStatus {
    PENDING = 'pending',
    PROCESSING = 'processing',
    COMPLETED = 'completed',
    FAILED = 'failed'
}

export enum EntityType {
    COMPANY = 'company',
    ROLE = 'role',
    TECHNOLOGY = 'technology',
    SKILL = 'skill',
    DATE = 'date',
    LOCATION = 'location',
    EDUCATION = 'education'
}

export enum QuestionCategory {
    TECHNICAL_KNOWLEDGE = 'technical_knowledge',
    PROBLEM_SOLVING = 'problem_solving',
    SYSTEM_DESIGN = 'system_design',
    BEHAVIORAL = 'behavioral',
    EXPERIENCE_BASED = 'experience_based',
    SITUATIONAL = 'situational',
    COMPANY_SPECIFIC = 'company_specific'
}

export enum QuestionType {
    MULTIPLE_CHOICE = 'multiple_choice',
    OPEN_ENDED = 'open_ended',
    CODING = 'coding',
    SCENARIO = 'scenario',
    TECHNICAL_DEEP_DIVE = 'technical_deep_dive'
}

// Persona-related types
export enum PersonaType {
    STUDENT = 'student',
    RECENT_GRADUATE = 'recent_graduate',
    PROFESSIONAL = 'professional',
    CAREER_CHANGER = 'career_changer',
    RETURNING_PROFESSIONAL = 'returning_professional',
    SENIOR_PROFESSIONAL = 'senior_professional',
    ENTREPRENEUR = 'entrepreneur'
}

export interface PersonaConfig {
    type: PersonaType;
    title: string;
    description: string;
    icon: string;
    suggestedFields: string[];
    requiredFields: string[];
    templates: PersonaTemplate;
    validationRules: PersonaValidationRules;
}

export interface PersonaTemplate {
    personalInfo?: Partial<PersonalInfo>;
    experience?: Partial<ExperienceInfo>;
    targetRole?: Partial<TargetRoleInfo>;
    skills?: Partial<SkillsInfo>;
    preferences?: Partial<PreferencesInfo>;
}

export interface PersonaValidationRules {
    minExperience?: number;
    maxExperience?: number;
    requiredSkills?: string[];
    suggestedEducation?: EducationLevel[];
    focusAreas?: string[];
}

export interface SalaryRange {
    min: number;
    max: number;
    currency: string;
}

// API Response types
export interface ApiResponse<T> {
    success: boolean;
    data?: T;
    error?: string;
    message?: string;
}

export interface PaginatedResponse<T> {
    items: T[];
    total: number;
    page: number;
    pageSize: number;
    totalPages: number;
}

// Form validation types
export interface ValidationError {
    field: string;
    message: string;
    code?: string;
}

export interface FormState<T> {
    data: T;
    errors: ValidationError[];
    isValid: boolean;
    isDirty: boolean;
    isSubmitting: boolean;
}

// Location and job search related types
export interface LocationPreference {
    type: LocationType;
    city?: string;
    state?: string;
    country?: string;
    radius?: number; // in miles/km
    isRemote?: boolean;
    isHybrid?: boolean;
}

export enum LocationType {
    SPECIFIC_CITY = 'specific_city',
    STATE_WIDE = 'state_wide',
    COUNTRY_WIDE = 'country_wide',
    REMOTE_ONLY = 'remote_only',
    HYBRID = 'hybrid',
    FLEXIBLE = 'flexible'
}

// Enhanced document types
export enum DocumentCategory {
    PERSONAL_DOCUMENTS = 'personal_documents',
    WORK_SAMPLES = 'work_samples',
    EDUCATIONAL = 'educational',
    CERTIFICATIONS = 'certifications',
    REFERENCES = 'references',
    PROJECTS = 'projects',
    MEDIA = 'media'
}

export interface DocumentAnnotation {
    id: string;
    type: AnnotationType;
    startIndex: number;
    endIndex: number;
    content: string;
    note?: string;
    color?: string;
    createdAt: string;
}

export enum AnnotationType {
    HIGHLIGHT = 'highlight',
    NOTE = 'note',
    BOOKMARK = 'bookmark',
    CORRECTION = 'correction',
    SUGGESTION = 'suggestion'
}

export interface DocumentFilter {
    types?: DocumentType[];
    categories?: DocumentCategory[];
    status?: ProcessingStatus[];
    dateRange?: {
        start: string;
        end: string;
    };
    tags?: string[];
    searchQuery?: string;
}

export interface DocumentSort {
    field: 'name' | 'uploadedAt' | 'size' | 'type' | 'status';
    direction: 'asc' | 'desc';
}

// File upload enhancements
export interface FileUploadProgress {
    fileId: string;
    fileName: string;
    progress: number;
    status: 'queued' | 'uploading' | 'processing' | 'completed' | 'error';
    error?: string;
    estimatedTimeRemaining?: number;
    uploadSpeed?: number; // bytes per second
}

export interface UploadZoneConfig {
    maxFiles: number;
    maxFileSize: number; // in bytes
    acceptedTypes: string[];
    allowMultiple: boolean;
    showPreview: boolean;
    enableDragSort: boolean;
}

// Enhanced document metadata
export interface EnhancedDocumentMetadata extends DocumentMetadata {
    fileType: string;
    mimeType: string;
    checksum?: string;
    extractedText?: string;
    thumbnailGenerated?: boolean;
    ocrApplied?: boolean;
    structureAnalyzed?: boolean;
    entitiesExtracted?: boolean;
}