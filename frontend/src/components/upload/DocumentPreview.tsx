import React, { useState } from 'react';
import { clsx } from 'clsx';
import {
    XIcon,
    FileTextIcon,
    DownloadIcon,
    RefreshCwIcon,
    AlertCircleIcon,
    CheckCircleIcon,
    TagIcon,
    ClockIcon
} from 'lucide-react';
import { Button } from '../ui/Button';
import { UploadedFile } from './FileUpload';
import { DocumentContent, ExtractedEntity, DocumentChunk, EntityType } from '../../types';

interface DocumentPreviewProps {
    file: UploadedFile;
    content?: DocumentContent;
    onClose: () => void;
    onReprocess?: () => void;
    className?: string;
}

export const DocumentPreview: React.FC<DocumentPreviewProps> = ({
    file,
    content,
    onClose,
    onReprocess,
    className
}) => {
    const [activeTab, setActiveTab] = useState<'content' | 'entities' | 'chunks'>('content');

    const formatFileSize = (bytes: number): string => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const getEntityTypeColor = (type: EntityType): string => {
        switch (type) {
            case EntityType.COMPANY:
                return 'bg-blue-100 text-blue-800';
            case EntityType.ROLE:
                return 'bg-green-100 text-green-800';
            case EntityType.TECHNOLOGY:
                return 'bg-purple-100 text-purple-800';
            case EntityType.SKILL:
                return 'bg-orange-100 text-orange-800';
            case EntityType.DATE:
                return 'bg-gray-100 text-gray-800';
            case EntityType.LOCATION:
                return 'bg-pink-100 text-pink-800';
            case EntityType.EDUCATION:
                return 'bg-indigo-100 text-indigo-800';
            default:
                return 'bg-gray-100 text-gray-800';
        }
    };

    const getEntityTypeIcon = (type: EntityType): string => {
        switch (type) {
            case EntityType.COMPANY:
                return '🏢';
            case EntityType.ROLE:
                return '👔';
            case EntityType.TECHNOLOGY:
                return '💻';
            case EntityType.SKILL:
                return '🎯';
            case EntityType.DATE:
                return '📅';
            case EntityType.LOCATION:
                return '📍';
            case EntityType.EDUCATION:
                return '🎓';
            default:
                return '📄';
        }
    };

    const highlightEntities = (text: string, entities: ExtractedEntity[]): React.ReactNode => {
        if (!entities || entities.length === 0) {
            return text;
        }

        // Sort entities by start index to process them in order
        const sortedEntities = [...entities].sort((a, b) => a.startIndex - b.startIndex);

        const result: React.ReactNode[] = [];
        let lastIndex = 0;

        sortedEntities.forEach((entity, index) => {
            // Add text before entity
            if (entity.startIndex > lastIndex) {
                result.push(text.slice(lastIndex, entity.startIndex));
            }

            // Add highlighted entity
            result.push(
                <span
                    key={index}
                    className={clsx(
                        'inline-flex items-center px-1 py-0.5 rounded text-xs font-medium',
                        getEntityTypeColor(entity.type)
                    )}
                    title={`${entity.type} (${Math.round(entity.confidence * 100)}% confidence)`}
                >
                    <span className="mr-1">{getEntityTypeIcon(entity.type)}</span>
                    {entity.value}
                </span>
            );

            lastIndex = entity.endIndex;
        });

        // Add remaining text
        if (lastIndex < text.length) {
            result.push(text.slice(lastIndex));
        }

        return result;
    };

    return (
        <div className={clsx('fixed inset-0 z-50 overflow-hidden', className)}>
            <div className="absolute inset-0 bg-black bg-opacity-50" onClick={onClose} />

            <div className="relative h-full flex">
                <div className="ml-auto w-full max-w-4xl bg-white shadow-xl flex flex-col">
                    {/* Header */}
                    <div className="flex items-center justify-between p-6 border-b border-gray-200">
                        <div className="flex items-center space-x-3">
                            <FileTextIcon className="w-6 h-6 text-gray-600" />
                            <div>
                                <h2 className="text-lg font-semibold text-gray-900">
                                    {file.file.name}
                                </h2>
                                <div className="flex items-center space-x-4 text-sm text-gray-500">
                                    <span>{formatFileSize(file.file.size)}</span>
                                    <span className="flex items-center">
                                        {file.status === 'completed' && <CheckCircleIcon className="w-4 h-4 text-green-500 mr-1" />}
                                        {file.status === 'error' && <AlertCircleIcon className="w-4 h-4 text-red-500 mr-1" />}
                                        {file.status === 'processing' && <ClockIcon className="w-4 h-4 text-blue-500 mr-1" />}
                                        <span className="capitalize">{file.status}</span>
                                    </span>
                                </div>
                            </div>
                        </div>

                        <div className="flex items-center space-x-2">
                            {onReprocess && (
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={onReprocess}
                                    className="flex items-center"
                                >
                                    <RefreshCwIcon className="w-4 h-4 mr-2" />
                                    Reprocess
                                </Button>
                            )}

                            <Button
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                    const url = URL.createObjectURL(file.file);
                                    const a = document.createElement('a');
                                    a.href = url;
                                    a.download = file.file.name;
                                    a.click();
                                    URL.revokeObjectURL(url);
                                }}
                                className="flex items-center"
                            >
                                <DownloadIcon className="w-4 h-4 mr-2" />
                                Download
                            </Button>

                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={onClose}
                            >
                                <XIcon className="w-5 h-5" />
                            </Button>
                        </div>
                    </div>

                    {/* Content */}
                    <div className="flex-1 flex flex-col overflow-hidden">
                        {file.status === 'error' ? (
                            <div className="flex-1 flex items-center justify-center">
                                <div className="text-center">
                                    <AlertCircleIcon className="w-12 h-12 text-red-500 mx-auto mb-4" />
                                    <h3 className="text-lg font-medium text-gray-900 mb-2">
                                        Processing Failed
                                    </h3>
                                    <p className="text-gray-600 mb-4">
                                        {file.error || 'An error occurred while processing this document.'}
                                    </p>
                                    {onReprocess && (
                                        <Button onClick={onReprocess} className="flex items-center">
                                            <RefreshCwIcon className="w-4 h-4 mr-2" />
                                            Try Again
                                        </Button>
                                    )}
                                </div>
                            </div>
                        ) : file.status === 'processing' ? (
                            <div className="flex-1 flex items-center justify-center">
                                <div className="text-center">
                                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4" />
                                    <h3 className="text-lg font-medium text-gray-900 mb-2">
                                        Processing Document
                                    </h3>
                                    <p className="text-gray-600">
                                        Extracting text and analyzing content...
                                    </p>
                                </div>
                            </div>
                        ) : content ? (
                            <>
                                {/* Tabs */}
                                <div className="border-b border-gray-200">
                                    <nav className="flex space-x-8 px-6">
                                        <button
                                            onClick={() => setActiveTab('content')}
                                            className={clsx(
                                                'py-4 px-1 border-b-2 font-medium text-sm',
                                                activeTab === 'content'
                                                    ? 'border-blue-500 text-blue-600'
                                                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                                            )}
                                        >
                                            Content
                                        </button>
                                        <button
                                            onClick={() => setActiveTab('entities')}
                                            className={clsx(
                                                'py-4 px-1 border-b-2 font-medium text-sm',
                                                activeTab === 'entities'
                                                    ? 'border-blue-500 text-blue-600'
                                                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                                            )}
                                        >
                                            Entities ({content.extractedEntities?.length || 0})
                                        </button>
                                        <button
                                            onClick={() => setActiveTab('chunks')}
                                            className={clsx(
                                                'py-4 px-1 border-b-2 font-medium text-sm',
                                                activeTab === 'chunks'
                                                    ? 'border-blue-500 text-blue-600'
                                                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                                            )}
                                        >
                                            Chunks ({content.chunks?.length || 0})
                                        </button>
                                    </nav>
                                </div>

                                {/* Tab Content */}
                                <div className="flex-1 overflow-auto p-6">
                                    {activeTab === 'content' && (
                                        <div className="prose max-w-none">
                                            <div className="bg-gray-50 p-4 rounded-lg">
                                                <pre className="whitespace-pre-wrap text-sm text-gray-800 font-mono">
                                                    {content.extractedEntities && content.extractedEntities.length > 0
                                                        ? highlightEntities(content.rawText, content.extractedEntities)
                                                        : content.rawText
                                                    }
                                                </pre>
                                            </div>

                                            {content.summary && (
                                                <div className="mt-6">
                                                    <h3 className="text-lg font-medium text-gray-900 mb-3">Summary</h3>
                                                    <div className="bg-blue-50 p-4 rounded-lg">
                                                        <p className="text-gray-800">{content.summary}</p>
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    )}

                                    {activeTab === 'entities' && (
                                        <div className="space-y-4">
                                            {content.extractedEntities && content.extractedEntities.length > 0 ? (
                                                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                                                    {content.extractedEntities.map((entity, index) => (
                                                        <div key={index} className="bg-white border border-gray-200 rounded-lg p-4">
                                                            <div className="flex items-center justify-between mb-2">
                                                                <span className={clsx(
                                                                    'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
                                                                    getEntityTypeColor(entity.type)
                                                                )}>
                                                                    <span className="mr-1">{getEntityTypeIcon(entity.type)}</span>
                                                                    {entity.type.replace('_', ' ')}
                                                                </span>
                                                                <span className="text-xs text-gray-500">
                                                                    {Math.round(entity.confidence * 100)}%
                                                                </span>
                                                            </div>
                                                            <p className="text-sm font-medium text-gray-900">
                                                                {entity.value}
                                                            </p>
                                                        </div>
                                                    ))}
                                                </div>
                                            ) : (
                                                <div className="text-center py-8">
                                                    <TagIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                                                    <p className="text-gray-500">No entities extracted from this document.</p>
                                                </div>
                                            )}
                                        </div>
                                    )}

                                    {activeTab === 'chunks' && (
                                        <div className="space-y-4">
                                            {content.chunks && content.chunks.length > 0 ? (
                                                content.chunks.map((chunk, index) => (
                                                    <div key={chunk.id} className="bg-white border border-gray-200 rounded-lg p-4">
                                                        <div className="flex items-center justify-between mb-3">
                                                            <h4 className="text-sm font-medium text-gray-900">
                                                                Chunk #{index + 1}
                                                            </h4>
                                                            <div className="flex items-center space-x-2 text-xs text-gray-500">
                                                                {chunk.metadata.section && (
                                                                    <span className="bg-gray-100 px-2 py-1 rounded">
                                                                        {chunk.metadata.section}
                                                                    </span>
                                                                )}
                                                                <span>
                                                                    Confidence: {Math.round(chunk.metadata.confidence * 100)}%
                                                                </span>
                                                            </div>
                                                        </div>
                                                        <p className="text-sm text-gray-800 leading-relaxed">
                                                            {chunk.content}
                                                        </p>
                                                    </div>
                                                ))
                                            ) : (
                                                <div className="text-center py-8">
                                                    <FileTextIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                                                    <p className="text-gray-500">No chunks generated for this document.</p>
                                                </div>
                                            )}
                                        </div>
                                    )}
                                </div>
                            </>
                        ) : (
                            <div className="flex-1 flex items-center justify-center">
                                <div className="text-center">
                                    <FileTextIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                                    <h3 className="text-lg font-medium text-gray-900 mb-2">
                                        No Content Available
                                    </h3>
                                    <p className="text-gray-600">
                                        This document hasn't been processed yet or content extraction failed.
                                    </p>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};