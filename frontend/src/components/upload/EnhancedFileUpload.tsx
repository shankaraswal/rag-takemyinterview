import React, { useCallback, useState, useRef, useEffect } from 'react';
import { useDropzone } from 'react-dropzone';
import { clsx } from 'clsx';
import {
    UploadIcon,
    FileTextIcon,
    AlertCircleIcon,
    CheckCircleIcon,
    XIcon,
    EyeIcon,
    TrashIcon,
    ImageIcon,
    FileIcon,
    FolderIcon,
    TagIcon,
    MoreHorizontalIcon,
    DownloadIcon,
    EditIcon,
    CopyIcon,
    StarIcon
} from 'lucide-react';
import { Button } from '../ui/Button';
import { Select } from '../ui/Select';
import { Input } from '../ui/Input';
import { DocumentType, DocumentCategory, FileUploadProgress, UploadZoneConfig } from '../../types';

export interface EnhancedUploadedFile {
    id: string;
    file: File;
    type: DocumentType;
    category: DocumentCategory;
    status: 'queued' | 'uploading' | 'processing' | 'completed' | 'error';
    progress?: number;
    error?: string;
    preview?: string;
    thumbnailUrl?: string;
    tags: string[];
    uploadSpeed?: number;
    estimatedTimeRemaining?: number;
    isStarred?: boolean;
}

interface EnhancedFileUploadProps {
    onFilesSelected: (files: EnhancedUploadedFile[]) => void;
    onFileRemove: (fileId: string) => void;
    onFilePreview?: (file: EnhancedUploadedFile) => void;
    onFileUpdate?: (fileId: string, updates: Partial<EnhancedUploadedFile>) => void;
    uploadedFiles: EnhancedUploadedFile[];
    config?: Partial<UploadZoneConfig>;
    disabled?: boolean;
    className?: string;
    showBulkActions?: boolean;
    showFileOrganization?: boolean;
}

const DEFAULT_CONFIG: UploadZoneConfig = {
    maxFiles: 20,
    maxFileSize: 50 * 1024 * 1024, // 50MB
    acceptedTypes: [
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/msword',
        'text/plain',
        'image/jpeg',
        'image/png',
        'image/gif',
        'image/webp',
        'application/vnd.ms-powerpoint',
        'application/vnd.openxmlformats-officedocument.presentationml.presentation'
    ],
    allowMultiple: true,
    showPreview: true,
    enableDragSort: true
};

const ACCEPTED_FILE_TYPES = {
    'application/pdf': ['.pdf'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    'application/msword': ['.doc'],
    'text/plain': ['.txt'],
    'image/jpeg': ['.jpg', '.jpeg'],
    'image/png': ['.png'],
    'image/gif': ['.gif'],
    'image/webp': ['.webp'],
    'application/vnd.ms-powerpoint': ['.ppt'],
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx']
};

const DOCUMENT_TYPE_OPTIONS = [
    { value: DocumentType.RESUME, label: 'Resume/CV' },
    { value: DocumentType.COVER_LETTER, label: 'Cover Letter' },
    { value: DocumentType.PORTFOLIO, label: 'Portfolio' },
    { value: DocumentType.TRANSCRIPT, label: 'Transcript' },
    { value: DocumentType.CERTIFICATE, label: 'Certificate' },
    { value: DocumentType.REFERENCE_LETTER, label: 'Reference Letter' },
    { value: DocumentType.WORK_SAMPLE, label: 'Work Sample' },
    { value: DocumentType.PROJECT_DOCUMENTATION, label: 'Project Documentation' },
    { value: DocumentType.RESEARCH_PAPER, label: 'Research Paper' },
    { value: DocumentType.PRESENTATION, label: 'Presentation' },
    { value: DocumentType.IMAGE, label: 'Image' },
    { value: DocumentType.OTHER, label: 'Other' }
];

const DOCUMENT_CATEGORY_OPTIONS = [
    { value: DocumentCategory.PERSONAL_DOCUMENTS, label: 'Personal Documents' },
    { value: DocumentCategory.WORK_SAMPLES, label: 'Work Samples' },
    { value: DocumentCategory.EDUCATIONAL, label: 'Educational' },
    { value: DocumentCategory.CERTIFICATIONS, label: 'Certifications' },
    { value: DocumentCategory.REFERENCES, label: 'References' },
    { value: DocumentCategory.PROJECTS, label: 'Projects' },
    { value: DocumentCategory.MEDIA, label: 'Media' }
];

export const EnhancedFileUpload: React.FC<EnhancedFileUploadProps> = ({
    onFilesSelected,
    onFileRemove,
    onFilePreview,
    onFileUpdate,
    uploadedFiles,
    config = {},
    disabled = false,
    className,
    showBulkActions = true,
    showFileOrganization = true
}) => {
    const [dragActive, setDragActive] = useState(false);
    const [selectedFiles, setSelectedFiles] = useState<Set<string>>(new Set());
    const [viewMode, setViewMode] = useState<'grid' | 'list'>('list');
    const [sortBy, setSortBy] = useState<'name' | 'date' | 'size' | 'type'>('date');
    const [filterBy, setFilterBy] = useState<DocumentCategory | 'all'>('all');
    const [searchQuery, setSearchQuery] = useState('');
    const fileInputRef = useRef<HTMLInputElement>(null);

    const finalConfig = { ...DEFAULT_CONFIG, ...config };

    const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
        if (rejectedFiles.length > 0) {
            console.warn('Rejected files:', rejectedFiles);
        }

        const newFiles: EnhancedUploadedFile[] = acceptedFiles.map(file => ({
            id: `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
            file,
            type: getDocumentType(file),
            category: getDocumentCategory(file),
            status: 'queued',
            progress: 0,
            tags: [],
            isStarred: false
        }));

        onFilesSelected(newFiles);
    }, [onFilesSelected]);

    const {
        getRootProps,
        getInputProps,
        isDragActive,
        isDragReject,
        fileRejections
    } = useDropzone({
        onDrop,
        accept: finalConfig.acceptedTypes.reduce((acc, type) => {
            acc[type] = ACCEPTED_FILE_TYPES[type as keyof typeof ACCEPTED_FILE_TYPES] || [];
            return acc;
        }, {} as Record<string, string[]>),
        maxSize: finalConfig.maxFileSize,
        maxFiles: finalConfig.maxFiles - uploadedFiles.length,
        disabled: disabled || uploadedFiles.length >= finalConfig.maxFiles,
        multiple: finalConfig.allowMultiple,
        onDragEnter: () => setDragActive(true),
        onDragLeave: () => setDragActive(false),
        onDropAccepted: () => setDragActive(false),
        onDropRejected: () => setDragActive(false)
    });

    const getDocumentType = (file: File): DocumentType => {
        const fileName = file.name.toLowerCase();
        const fileType = file.type;

        if (fileType.startsWith('image/')) {
            return DocumentType.IMAGE;
        }

        if (fileName.includes('resume') || fileName.includes('cv')) {
            return DocumentType.RESUME;
        }
        if (fileName.includes('cover') || fileName.includes('letter')) {
            return DocumentType.COVER_LETTER;
        }
        if (fileName.includes('portfolio')) {
            return DocumentType.PORTFOLIO;
        }
        if (fileName.includes('transcript')) {
            return DocumentType.TRANSCRIPT;
        }
        if (fileName.includes('certificate') || fileName.includes('certification')) {
            return DocumentType.CERTIFICATE;
        }
        if (fileName.includes('reference')) {
            return DocumentType.REFERENCE_LETTER;
        }
        if (fileType.includes('presentation')) {
            return DocumentType.PRESENTATION;
        }

        return DocumentType.OTHER;
    };

    const getDocumentCategory = (file: File): DocumentCategory => {
        const type = getDocumentType(file);

        switch (type) {
            case DocumentType.RESUME:
            case DocumentType.COVER_LETTER:
                return DocumentCategory.PERSONAL_DOCUMENTS;
            case DocumentType.PORTFOLIO:
            case DocumentType.WORK_SAMPLE:
            case DocumentType.PROJECT_DOCUMENTATION:
                return DocumentCategory.WORK_SAMPLES;
            case DocumentType.TRANSCRIPT:
                return DocumentCategory.EDUCATIONAL;
            case DocumentType.CERTIFICATE:
                return DocumentCategory.CERTIFICATIONS;
            case DocumentType.REFERENCE_LETTER:
                return DocumentCategory.REFERENCES;
            case DocumentType.PRESENTATION:
            case DocumentType.RESEARCH_PAPER:
                return DocumentCategory.PROJECTS;
            case DocumentType.IMAGE:
                return DocumentCategory.MEDIA;
            default:
                return DocumentCategory.PERSONAL_DOCUMENTS;
        }
    };

    const formatFileSize = (bytes: number): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const formatUploadSpeed = (bytesPerSecond: number): string => {
        return `${formatFileSize(bytesPerSecond)}/s`;
    };

    const formatTimeRemaining = (seconds: number): string => {
        if (seconds < 60) return `${Math.round(seconds)}s`;
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        return `${minutes}m ${Math.round(remainingSeconds)}s`;
    };

    const getFileIcon = (file: File) => {
        const type = file.type;
        if (type.startsWith('image/')) return <ImageIcon className="w-5 h-5" />;
        if (type.includes('pdf')) return <FileTextIcon className="w-5 h-5" />;
        if (type.includes('word') || type.includes('document')) return <FileTextIcon className="w-5 h-5" />;
        if (type.includes('presentation')) return <FileIcon className="w-5 h-5" />;
        return <FileIcon className="w-5 h-5" />;
    };

    const getStatusIcon = (status: EnhancedUploadedFile['status']) => {
        switch (status) {
            case 'queued':
                return <div className="w-4 h-4 rounded-full border-2 border-gray-300" />;
            case 'uploading':
            case 'processing':
                return <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600" />;
            case 'completed':
                return <CheckCircleIcon className="w-4 h-4 text-green-600" />;
            case 'error':
                return <AlertCircleIcon className="w-4 h-4 text-red-600" />;
            default:
                return null;
        }
    };

    const getStatusColor = (status: EnhancedUploadedFile['status']) => {
        switch (status) {
            case 'queued':
                return 'bg-gray-100 text-gray-800';
            case 'uploading':
            case 'processing':
                return 'bg-blue-100 text-blue-800';
            case 'completed':
                return 'bg-green-100 text-green-800';
            case 'error':
                return 'bg-red-100 text-red-800';
            default:
                return 'bg-gray-100 text-gray-800';
        }
    };

    const filteredFiles = uploadedFiles.filter(file => {
        const matchesCategory = filterBy === 'all' || file.category === filterBy;
        const matchesSearch = !searchQuery ||
            file.file.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
            file.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()));
        return matchesCategory && matchesSearch;
    });

    const sortedFiles = [...filteredFiles].sort((a, b) => {
        switch (sortBy) {
            case 'name':
                return a.file.name.localeCompare(b.file.name);
            case 'size':
                return b.file.size - a.file.size;
            case 'type':
                return a.type.localeCompare(b.type);
            case 'date':
            default:
                return b.file.lastModified - a.file.lastModified;
        }
    });

    const handleBulkAction = (action: 'delete' | 'star' | 'unstar') => {
        selectedFiles.forEach(fileId => {
            if (action === 'delete') {
                onFileRemove(fileId);
            } else if (action === 'star' || action === 'unstar') {
                onFileUpdate?.(fileId, { isStarred: action === 'star' });
            }
        });
        setSelectedFiles(new Set());
    };

    const toggleFileSelection = (fileId: string) => {
        const newSelection = new Set(selectedFiles);
        if (newSelection.has(fileId)) {
            newSelection.delete(fileId);
        } else {
            newSelection.add(fileId);
        }
        setSelectedFiles(newSelection);
    };

    const selectAllFiles = () => {
        if (selectedFiles.size === sortedFiles.length) {
            setSelectedFiles(new Set());
        } else {
            setSelectedFiles(new Set(sortedFiles.map(f => f.id)));
        }
    };

    return (
        <div className={clsx('w-full', className)}>
            {/* Upload Area */}
            <div
                {...getRootProps()}
                className={clsx(
                    'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-all duration-200',
                    isDragActive && !isDragReject && 'border-blue-400 bg-blue-50 scale-105',
                    isDragReject && 'border-red-400 bg-red-50',
                    !isDragActive && !isDragReject && 'border-gray-300 hover:border-gray-400 hover:bg-gray-50',
                    disabled && 'cursor-not-allowed opacity-50'
                )}
            >
                <input {...getInputProps()} ref={fileInputRef} />

                <div className="flex flex-col items-center space-y-4">
                    <div className={clsx(
                        'w-16 h-16 rounded-full flex items-center justify-center transition-colors',
                        isDragActive && !isDragReject && 'bg-blue-100',
                        isDragReject && 'bg-red-100',
                        !isDragActive && !isDragReject && 'bg-gray-100'
                    )}>
                        <UploadIcon className={clsx(
                            'w-8 h-8',
                            isDragActive && !isDragReject && 'text-blue-500',
                            isDragReject && 'text-red-500',
                            !isDragActive && !isDragReject && 'text-gray-400'
                        )} />
                    </div>

                    <div>
                        <p className="text-lg font-medium text-gray-900">
                            {isDragActive ? 'Drop files here' : 'Upload your documents'}
                        </p>
                        <p className="text-sm text-gray-500 mt-1">
                            Drag and drop files here, or click to browse
                        </p>
                    </div>

                    <div className="text-xs text-gray-400 space-y-1 text-center">
                        <p>Supported formats: PDF, DOCX, DOC, TXT, JPG, PNG, GIF, WEBP, PPT, PPTX</p>
                        <p>Maximum file size: {formatFileSize(finalConfig.maxFileSize)}</p>
                        <p>Maximum files: {finalConfig.maxFiles}</p>
                    </div>

                    <Button
                        type="button"
                        variant="outline"
                        onClick={(e) => {
                            e.stopPropagation();
                            fileInputRef.current?.click();
                        }}
                        className="mt-4"
                    >
                        Choose Files
                    </Button>
                </div>
            </div>

            {/* File Rejections */}
            {fileRejections.length > 0 && (
                <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-md">
                    <h4 className="text-sm font-medium text-red-800 mb-2">
                        Some files were rejected:
                    </h4>
                    <ul className="text-sm text-red-700 space-y-1">
                        {fileRejections.map(({ file, errors }) => (
                            <li key={file.name}>
                                <strong>{file.name}:</strong> {errors.map(e => e.message).join(', ')}
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            {/* File Management Controls */}
            {uploadedFiles.length > 0 && showFileOrganization && (
                <div className="mt-6 space-y-4">
                    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                        <h3 className="text-lg font-medium text-gray-900">
                            Uploaded Files ({uploadedFiles.length})
                        </h3>

                        <div className="flex flex-wrap items-center gap-2">
                            {/* Search */}
                            <Input
                                type="text"
                                placeholder="Search files..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="w-48"
                            />

                            {/* Filter */}
                            <Select
                                value={filterBy}
                                onValueChange={(value) => setFilterBy(value as DocumentCategory | 'all')}
                            >
                                <option value="all">All Categories</option>
                                {DOCUMENT_CATEGORY_OPTIONS.map(option => (
                                    <option key={option.value} value={option.value}>
                                        {option.label}
                                    </option>
                                ))}
                            </Select>

                            {/* Sort */}
                            <Select
                                value={sortBy}
                                onValueChange={(value) => setSortBy(value as typeof sortBy)}
                            >
                                <option value="date">Sort by Date</option>
                                <option value="name">Sort by Name</option>
                                <option value="size">Sort by Size</option>
                                <option value="type">Sort by Type</option>
                            </Select>

                            {/* View Mode */}
                            <div className="flex border border-gray-300 rounded-md">
                                <button
                                    onClick={() => setViewMode('list')}
                                    className={clsx(
                                        'px-3 py-1 text-sm',
                                        viewMode === 'list' ? 'bg-blue-100 text-blue-700' : 'text-gray-600 hover:text-gray-800'
                                    )}
                                >
                                    List
                                </button>
                                <button
                                    onClick={() => setViewMode('grid')}
                                    className={clsx(
                                        'px-3 py-1 text-sm border-l border-gray-300',
                                        viewMode === 'grid' ? 'bg-blue-100 text-blue-700' : 'text-gray-600 hover:text-gray-800'
                                    )}
                                >
                                    Grid
                                </button>
                            </div>
                        </div>
                    </div>

                    {/* Bulk Actions */}
                    {showBulkActions && selectedFiles.size > 0 && (
                        <div className="flex items-center gap-2 p-3 bg-blue-50 border border-blue-200 rounded-md">
                            <span className="text-sm text-blue-800">
                                {selectedFiles.size} file(s) selected
                            </span>
                            <div className="flex gap-2 ml-auto">
                                <Button
                                    size="sm"
                                    variant="outline"
                                    onClick={() => handleBulkAction('star')}
                                >
                                    <StarIcon className="w-4 h-4 mr-1" />
                                    Star
                                </Button>
                                <Button
                                    size="sm"
                                    variant="outline"
                                    onClick={() => handleBulkAction('delete')}
                                    className="text-red-600 hover:text-red-700"
                                >
                                    <TrashIcon className="w-4 h-4 mr-1" />
                                    Delete
                                </Button>
                            </div>
                        </div>
                    )}

                    {/* Files List/Grid */}
                    {viewMode === 'list' ? (
                        <div className="space-y-2">
                            {/* Header */}
                            <div className="flex items-center p-3 bg-gray-50 rounded-md text-sm font-medium text-gray-700">
                                <input
                                    type="checkbox"
                                    checked={selectedFiles.size === sortedFiles.length && sortedFiles.length > 0}
                                    onChange={selectAllFiles}
                                    className="mr-3"
                                />
                                <div className="flex-1">Name</div>
                                <div className="w-24 text-center">Type</div>
                                <div className="w-20 text-center">Size</div>
                                <div className="w-24 text-center">Status</div>
                                <div className="w-20"></div>
                            </div>

                            {/* File Rows */}
                            {sortedFiles.map((uploadedFile) => (
                                <FileListItem
                                    key={uploadedFile.id}
                                    file={uploadedFile}
                                    isSelected={selectedFiles.has(uploadedFile.id)}
                                    onToggleSelect={() => toggleFileSelection(uploadedFile.id)}
                                    onPreview={() => onFilePreview?.(uploadedFile)}
                                    onRemove={() => onFileRemove(uploadedFile.id)}
                                    onUpdate={(updates) => onFileUpdate?.(uploadedFile.id, updates)}
                                />
                            ))}
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                            {sortedFiles.map((uploadedFile) => (
                                <FileGridItem
                                    key={uploadedFile.id}
                                    file={uploadedFile}
                                    isSelected={selectedFiles.has(uploadedFile.id)}
                                    onToggleSelect={() => toggleFileSelection(uploadedFile.id)}
                                    onPreview={() => onFilePreview?.(uploadedFile)}
                                    onRemove={() => onFileRemove(uploadedFile.id)}
                                    onUpdate={(updates) => onFileUpdate?.(uploadedFile.id, updates)}
                                />
                            ))}
                        </div>
                    )}

                    {sortedFiles.length === 0 && (
                        <div className="text-center py-8 text-gray-500">
                            {uploadedFiles.length === 0 ? 'No files uploaded yet' : 'No files match your search criteria'}
                        </div>
                    )}
                </div>
            )}

            {/* Upload Limit Warning */}
            {uploadedFiles.length >= finalConfig.maxFiles && (
                <div className="mt-4 p-4 bg-yellow-50 border border-yellow-200 rounded-md">
                    <p className="text-sm text-yellow-800">
                        You have reached the maximum number of files ({finalConfig.maxFiles}).
                        Remove some files to upload more.
                    </p>
                </div>
            )}
        </div>
    );
};

// File List Item Component
interface FileListItemProps {
    file: EnhancedUploadedFile;
    isSelected: boolean;
    onToggleSelect: () => void;
    onPreview: () => void;
    onRemove: () => void;
    onUpdate: (updates: Partial<EnhancedUploadedFile>) => void;
}

const FileListItem: React.FC<FileListItemProps> = ({
    file,
    isSelected,
    onToggleSelect,
    onPreview,
    onRemove,
    onUpdate
}) => {
    const formatFileSize = (bytes: number): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const getFileIcon = (file: File) => {
        const type = file.type;
        if (type.startsWith('image/')) return <ImageIcon className="w-4 h-4" />;
        if (type.includes('pdf')) return <FileTextIcon className="w-4 h-4" />;
        if (type.includes('word') || type.includes('document')) return <FileTextIcon className="w-4 h-4" />;
        if (type.includes('presentation')) return <FileIcon className="w-4 h-4" />;
        return <FileIcon className="w-4 h-4" />;
    };

    const getStatusIcon = (status: EnhancedUploadedFile['status']) => {
        switch (status) {
            case 'queued':
                return <div className="w-4 h-4 rounded-full border-2 border-gray-300" />;
            case 'uploading':
            case 'processing':
                return <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600" />;
            case 'completed':
                return <CheckCircleIcon className="w-4 h-4 text-green-600" />;
            case 'error':
                return <AlertCircleIcon className="w-4 h-4 text-red-600" />;
            default:
                return null;
        }
    };

    const getStatusColor = (status: EnhancedUploadedFile['status']) => {
        switch (status) {
            case 'queued':
                return 'bg-gray-100 text-gray-800';
            case 'uploading':
            case 'processing':
                return 'bg-blue-100 text-blue-800';
            case 'completed':
                return 'bg-green-100 text-green-800';
            case 'error':
                return 'bg-red-100 text-red-800';
            default:
                return 'bg-gray-100 text-gray-800';
        }
    };

    return (
        <div className={clsx(
            'flex items-center p-3 bg-white border rounded-md hover:bg-gray-50 transition-colors',
            isSelected && 'ring-2 ring-blue-500 bg-blue-50'
        )}>
            <input
                type="checkbox"
                checked={isSelected}
                onChange={onToggleSelect}
                className="mr-3"
            />

            <div className="flex items-center flex-1 min-w-0">
                <div className="flex-shrink-0 mr-3">
                    {getFileIcon(file.file)}
                </div>
                <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-gray-900 truncate">
                        {file.file.name}
                    </p>
                    {file.tags.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-1">
                            {file.tags.slice(0, 2).map(tag => (
                                <span key={tag} className="inline-flex items-center px-1.5 py-0.5 rounded text-xs bg-gray-100 text-gray-700">
                                    {tag}
                                </span>
                            ))}
                            {file.tags.length > 2 && (
                                <span className="text-xs text-gray-500">+{file.tags.length - 2} more</span>
                            )}
                        </div>
                    )}
                </div>
            </div>

            <div className="w-24 text-center text-sm text-gray-600">
                {file.type.replace('_', ' ')}
            </div>

            <div className="w-20 text-center text-sm text-gray-600">
                {formatFileSize(file.file.size)}
            </div>

            <div className="w-24 text-center">
                <span className={clsx(
                    'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
                    getStatusColor(file.status)
                )}>
                    {getStatusIcon(file.status)}
                    <span className="ml-1 capitalize">{file.status}</span>
                </span>
            </div>

            <div className="w-20 flex items-center justify-end space-x-1">
                {file.isStarred && (
                    <StarIcon className="w-4 h-4 text-yellow-500 fill-current" />
                )}

                {file.status === 'completed' && (
                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={onPreview}
                        className="text-blue-600 hover:text-blue-700"
                    >
                        <EyeIcon className="w-4 h-4" />
                    </Button>
                )}

                <Button
                    variant="ghost"
                    size="sm"
                    onClick={onRemove}
                    className="text-red-600 hover:text-red-700"
                >
                    <TrashIcon className="w-4 h-4" />
                </Button>
            </div>

            {/* Progress Bar */}
            {(file.status === 'uploading' || file.status === 'processing') && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gray-200 rounded-b-md overflow-hidden">
                    <div
                        className="h-full bg-blue-600 transition-all duration-300"
                        style={{ width: `${file.progress || 0}%` }}
                    />
                </div>
            )}
        </div>
    );
};

// File Grid Item Component
interface FileGridItemProps {
    file: EnhancedUploadedFile;
    isSelected: boolean;
    onToggleSelect: () => void;
    onPreview: () => void;
    onRemove: () => void;
    onUpdate: (updates: Partial<EnhancedUploadedFile>) => void;
}

const FileGridItem: React.FC<FileGridItemProps> = ({
    file,
    isSelected,
    onToggleSelect,
    onPreview,
    onRemove,
    onUpdate
}) => {
    const formatFileSize = (bytes: number): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const getFileIcon = (file: File) => {
        const type = file.type;
        if (type.startsWith('image/')) return <ImageIcon className="w-8 h-8" />;
        if (type.includes('pdf')) return <FileTextIcon className="w-8 h-8" />;
        if (type.includes('word') || type.includes('document')) return <FileTextIcon className="w-8 h-8" />;
        if (type.includes('presentation')) return <FileIcon className="w-8 h-8" />;
        return <FileIcon className="w-8 h-8" />;
    };

    const getStatusIcon = (status: EnhancedUploadedFile['status']) => {
        switch (status) {
            case 'queued':
                return <div className="w-4 h-4 rounded-full border-2 border-gray-300" />;
            case 'uploading':
            case 'processing':
                return <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600" />;
            case 'completed':
                return <CheckCircleIcon className="w-4 h-4 text-green-600" />;
            case 'error':
                return <AlertCircleIcon className="w-4 h-4 text-red-600" />;
            default:
                return null;
        }
    };

    return (
        <div className={clsx(
            'relative bg-white border rounded-lg p-4 hover:shadow-md transition-all cursor-pointer',
            isSelected && 'ring-2 ring-blue-500 bg-blue-50'
        )}>
            <input
                type="checkbox"
                checked={isSelected}
                onChange={onToggleSelect}
                className="absolute top-2 left-2 z-10"
            />

            {file.isStarred && (
                <StarIcon className="absolute top-2 right-2 w-4 h-4 text-yellow-500 fill-current" />
            )}

            <div className="flex flex-col items-center text-center">
                <div className="mb-3 text-gray-400">
                    {file.thumbnailUrl ? (
                        <img
                            src={file.thumbnailUrl}
                            alt={file.file.name}
                            className="w-16 h-16 object-cover rounded"
                        />
                    ) : (
                        getFileIcon(file.file)
                    )}
                </div>

                <h4 className="text-sm font-medium text-gray-900 truncate w-full mb-1">
                    {file.file.name}
                </h4>

                <p className="text-xs text-gray-500 mb-2">
                    {formatFileSize(file.file.size)}
                </p>

                <div className="flex items-center justify-center mb-3">
                    {getStatusIcon(file.status)}
                    <span className="ml-1 text-xs text-gray-600 capitalize">{file.status}</span>
                </div>

                {file.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1 mb-3 justify-center">
                        {file.tags.slice(0, 2).map(tag => (
                            <span key={tag} className="inline-flex items-center px-1.5 py-0.5 rounded text-xs bg-gray-100 text-gray-700">
                                {tag}
                            </span>
                        ))}
                    </div>
                )}

                <div className="flex items-center space-x-2">
                    {file.status === 'completed' && (
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={onPreview}
                            className="text-blue-600 hover:text-blue-700"
                        >
                            <EyeIcon className="w-4 h-4" />
                        </Button>
                    )}

                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={onRemove}
                        className="text-red-600 hover:text-red-700"
                    >
                        <TrashIcon className="w-4 h-4" />
                    </Button>
                </div>
            </div>

            {/* Progress Bar */}
            {(file.status === 'uploading' || file.status === 'processing') && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-gray-200 rounded-b-lg overflow-hidden">
                    <div
                        className="h-full bg-blue-600 transition-all duration-300"
                        style={{ width: `${file.progress || 0}%` }}
                    />
                </div>
            )}
        </div>
    );
};