import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { clsx } from 'clsx';
import {
    UploadIcon,
    FileTextIcon,
    AlertCircleIcon,
    CheckCircleIcon,
    XIcon,
    EyeIcon,
    TrashIcon
} from 'lucide-react';
import { Button } from '../ui/Button';
import { DocumentType } from '../../types';

export interface UploadedFile {
    id: string;
    file: File;
    type: DocumentType;
    status: 'uploading' | 'processing' | 'completed' | 'error';
    progress?: number;
    error?: string;
    preview?: string;
}

interface FileUploadProps {
    onFilesSelected: (files: UploadedFile[]) => void;
    onFileRemove: (fileId: string) => void;
    onFilePreview?: (file: UploadedFile) => void;
    uploadedFiles: UploadedFile[];
    maxFiles?: number;
    maxSize?: number; // in bytes
    acceptedTypes?: string[];
    disabled?: boolean;
    className?: string;
}

const ACCEPTED_FILE_TYPES = {
    'application/pdf': ['.pdf'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    'application/msword': ['.doc'],
    'text/plain': ['.txt']
};

const DEFAULT_MAX_SIZE = 50 * 1024 * 1024; // 50MB

export const FileUpload: React.FC<FileUploadProps> = ({
    onFilesSelected,
    onFileRemove,
    onFilePreview,
    uploadedFiles,
    maxFiles = 10,
    maxSize = DEFAULT_MAX_SIZE,
    acceptedTypes = Object.keys(ACCEPTED_FILE_TYPES),
    disabled = false,
    className
}) => {
    const [dragActive, setDragActive] = useState(false);

    const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
        // Handle rejected files
        if (rejectedFiles.length > 0) {
            console.warn('Rejected files:', rejectedFiles);
        }

        // Process accepted files
        const newFiles: UploadedFile[] = acceptedFiles.map(file => ({
            id: `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
            file,
            type: getDocumentType(file),
            status: 'uploading',
            progress: 0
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
        accept: acceptedTypes.reduce((acc, type) => {
            acc[type] = ACCEPTED_FILE_TYPES[type as keyof typeof ACCEPTED_FILE_TYPES] || [];
            return acc;
        }, {} as Record<string, string[]>),
        maxSize,
        maxFiles: maxFiles - uploadedFiles.length,
        disabled: disabled || uploadedFiles.length >= maxFiles,
        onDragEnter: () => setDragActive(true),
        onDragLeave: () => setDragActive(false),
        onDropAccepted: () => setDragActive(false),
        onDropRejected: () => setDragActive(false)
    });

    const getDocumentType = (file: File): DocumentType => {
        const fileName = file.name.toLowerCase();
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
        return DocumentType.OTHER;
    };

    const formatFileSize = (bytes: number): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const getFileIcon = (file: File) => {
        const type = file.type;
        if (type.includes('pdf')) return '📄';
        if (type.includes('word') || type.includes('document')) return '📝';
        if (type.includes('text')) return '📃';
        return '📄';
    };

    const getStatusIcon = (status: UploadedFile['status']) => {
        switch (status) {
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

    const getStatusColor = (status: UploadedFile['status']) => {
        switch (status) {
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
        <div className={clsx('w-full', className)}>
            {/* Upload Area */}
            <div
                {...getRootProps()}
                className={clsx(
                    'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors',
                    isDragActive && !isDragReject && 'border-blue-400 bg-blue-50',
                    isDragReject && 'border-red-400 bg-red-50',
                    !isDragActive && !isDragReject && 'border-gray-300 hover:border-gray-400',
                    disabled && 'cursor-not-allowed opacity-50'
                )}
            >
                <input {...getInputProps()} />

                <div className="flex flex-col items-center space-y-4">
                    <UploadIcon className={clsx(
                        'w-12 h-12',
                        isDragActive && !isDragReject && 'text-blue-500',
                        isDragReject && 'text-red-500',
                        !isDragActive && !isDragReject && 'text-gray-400'
                    )} />

                    <div>
                        <p className="text-lg font-medium text-gray-900">
                            {isDragActive ? 'Drop files here' : 'Upload your documents'}
                        </p>
                        <p className="text-sm text-gray-500 mt-1">
                            Drag and drop files here, or click to browse
                        </p>
                    </div>

                    <div className="text-xs text-gray-400 space-y-1">
                        <p>Supported formats: PDF, DOCX, DOC, TXT</p>
                        <p>Maximum file size: {formatFileSize(maxSize)}</p>
                        <p>Maximum files: {maxFiles}</p>
                    </div>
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

            {/* Uploaded Files List */}
            {uploadedFiles.length > 0 && (
                <div className="mt-6">
                    <h3 className="text-lg font-medium text-gray-900 mb-4">
                        Uploaded Files ({uploadedFiles.length})
                    </h3>

                    <div className="space-y-3">
                        {uploadedFiles.map((uploadedFile) => (
                            <div
                                key={uploadedFile.id}
                                className="flex items-center justify-between p-4 bg-white border border-gray-200 rounded-lg shadow-sm"
                            >
                                <div className="flex items-center space-x-3 flex-1">
                                    <div className="text-2xl">
                                        {getFileIcon(uploadedFile.file)}
                                    </div>

                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-medium text-gray-900 truncate">
                                            {uploadedFile.file.name}
                                        </p>
                                        <div className="flex items-center space-x-2 mt-1">
                                            <span className="text-xs text-gray-500">
                                                {formatFileSize(uploadedFile.file.size)}
                                            </span>
                                            <span className={clsx(
                                                'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
                                                getStatusColor(uploadedFile.status)
                                            )}>
                                                {getStatusIcon(uploadedFile.status)}
                                                <span className="ml-1 capitalize">{uploadedFile.status}</span>
                                            </span>
                                        </div>

                                        {/* Progress Bar */}
                                        {(uploadedFile.status === 'uploading' || uploadedFile.status === 'processing') && (
                                            <div className="mt-2">
                                                <div className="bg-gray-200 rounded-full h-2">
                                                    <div
                                                        className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                                                        style={{ width: `${uploadedFile.progress || 0}%` }}
                                                    />
                                                </div>
                                            </div>
                                        )}

                                        {/* Error Message */}
                                        {uploadedFile.error && (
                                            <p className="text-xs text-red-600 mt-1">
                                                {uploadedFile.error}
                                            </p>
                                        )}
                                    </div>
                                </div>

                                <div className="flex items-center space-x-2">
                                    {/* Preview Button */}
                                    {uploadedFile.status === 'completed' && onFilePreview && (
                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            onClick={() => onFilePreview(uploadedFile)}
                                            className="text-blue-600 hover:text-blue-700"
                                        >
                                            <EyeIcon className="w-4 h-4" />
                                        </Button>
                                    )}

                                    {/* Remove Button */}
                                    <Button
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => onFileRemove(uploadedFile.id)}
                                        className="text-red-600 hover:text-red-700"
                                    >
                                        <TrashIcon className="w-4 h-4" />
                                    </Button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Upload Limit Warning */}
            {uploadedFiles.length >= maxFiles && (
                <div className="mt-4 p-4 bg-yellow-50 border border-yellow-200 rounded-md">
                    <p className="text-sm text-yellow-800">
                        You have reached the maximum number of files ({maxFiles}).
                        Remove some files to upload more.
                    </p>
                </div>
            )}
        </div>
    );
};