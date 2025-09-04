import React, { useState, useEffect } from 'react';
import { FileUpload, UploadedFile } from '../upload/FileUpload';
import { DocumentPreview } from '../upload/DocumentPreview';
import { useDocumentUpload } from '../../hooks/useDocumentUpload';
import { Document, DocumentContent } from '../../types';
import { Button } from '../ui/Button';
import { RefreshCwIcon, AlertCircleIcon, CheckCircleIcon } from 'lucide-react';

interface DocumentManagerProps {
    profileId: string;
    onDocumentsChange?: (documents: Document[]) => void;
    className?: string;
}

export const DocumentManager: React.FC<DocumentManagerProps> = ({
    profileId,
    onDocumentsChange,
    className
}) => {
    const [previewFile, setPreviewFile] = useState<UploadedFile | null>(null);
    const [previewContent, setPreviewContent] = useState<DocumentContent | null>(null);
    const [existingDocuments, setExistingDocuments] = useState<Document[]>([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const {
        uploadedFiles,
        isUploading,
        handleFilesSelected,
        handleFileRemove,
        getDocumentsByProfile,
        deleteDocument,
        reprocessDocument
    } = useDocumentUpload({
        profileId,
        onUploadComplete: (document) => {
            console.log('Document upload completed:', document);
            loadExistingDocuments();
        },
        onUploadError: (error) => {
            console.error('Document upload error:', error);
            setError(error);
        }
    });

    const loadExistingDocuments = async () => {
        try {
            setLoading(true);
            setError(null);
            const documents = await getDocumentsByProfile();
            setExistingDocuments(documents);
            onDocumentsChange?.(documents);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to load documents');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (profileId) {
            loadExistingDocuments();
        }
    }, [profileId]);

    const handleFilePreview = async (file: UploadedFile) => {
        setPreviewFile(file);

        // If this is a completed upload, try to get the content
        if (file.status === 'completed') {
            try {
                // Find the corresponding document in existing documents
                const document = existingDocuments.find(doc => doc.name === file.file.name);
                if (document && document.content) {
                    setPreviewContent(document.content);
                }
            } catch (err) {
                console.error('Error loading document content:', err);
            }
        }
    };

    const handleDeleteDocument = async (documentId: string) => {
        try {
            await deleteDocument(documentId);
            await loadExistingDocuments();
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to delete document');
        }
    };

    const handleReprocessDocument = async (documentId: string) => {
        try {
            await reprocessDocument(documentId);
            // The hook will handle status polling
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to reprocess document');
        }
    };

    const closePreview = () => {
        setPreviewFile(null);
        setPreviewContent(null);
    };

    const totalDocuments = uploadedFiles.length + existingDocuments.length;
    const completedDocuments = uploadedFiles.filter(f => f.status === 'completed').length +
        existingDocuments.filter(d => d.status === 'completed').length;

    return (
        <div className={className}>
            {/* Header */}
            <div className="mb-6">
                <div className="flex items-center justify-between">
                    <div>
                        <h2 className="text-2xl font-bold text-gray-900">Document Management</h2>
                        <p className="text-gray-600 mt-1">
                            Upload your resume, cover letter, and other relevant documents
                        </p>
                    </div>

                    <Button
                        variant="outline"
                        onClick={loadExistingDocuments}
                        disabled={loading}
                        className="flex items-center"
                    >
                        <RefreshCwIcon className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
                        Refresh
                    </Button>
                </div>

                {/* Stats */}
                <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="bg-blue-50 p-4 rounded-lg">
                        <div className="flex items-center">
                            <div className="text-2xl font-bold text-blue-600">{totalDocuments}</div>
                            <div className="ml-2 text-sm text-blue-600">Total Documents</div>
                        </div>
                    </div>

                    <div className="bg-green-50 p-4 rounded-lg">
                        <div className="flex items-center">
                            <CheckCircleIcon className="w-5 h-5 text-green-600 mr-2" />
                            <div className="text-2xl font-bold text-green-600">{completedDocuments}</div>
                            <div className="ml-2 text-sm text-green-600">Processed</div>
                        </div>
                    </div>

                    <div className="bg-yellow-50 p-4 rounded-lg">
                        <div className="flex items-center">
                            <div className="text-2xl font-bold text-yellow-600">
                                {uploadedFiles.filter(f => f.status === 'processing' || f.status === 'uploading').length}
                            </div>
                            <div className="ml-2 text-sm text-yellow-600">Processing</div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Error Display */}
            {error && (
                <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-md">
                    <div className="flex items-center">
                        <AlertCircleIcon className="w-5 h-5 text-red-500 mr-2" />
                        <p className="text-red-700">{error}</p>
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => setError(null)}
                            className="ml-auto text-red-600"
                        >
                            Dismiss
                        </Button>
                    </div>
                </div>
            )}

            {/* File Upload */}
            <FileUpload
                onFilesSelected={handleFilesSelected}
                onFileRemove={handleFileRemove}
                onFilePreview={handleFilePreview}
                uploadedFiles={uploadedFiles}
                disabled={isUploading}
                className="mb-8"
            />

            {/* Existing Documents */}
            {existingDocuments.length > 0 && (
                <div className="mt-8">
                    <h3 className="text-lg font-medium text-gray-900 mb-4">
                        Previously Uploaded Documents
                    </h3>

                    <div className="space-y-3">
                        {existingDocuments.map((document) => (
                            <div
                                key={document.id}
                                className="flex items-center justify-between p-4 bg-white border border-gray-200 rounded-lg shadow-sm"
                            >
                                <div className="flex items-center space-x-3 flex-1">
                                    <div className="text-2xl">
                                        {document.type === 'resume' ? '📄' :
                                            document.type === 'cover_letter' ? '📝' :
                                                document.type === 'portfolio' ? '🎨' : '📄'}
                                    </div>

                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-medium text-gray-900 truncate">
                                            {document.name}
                                        </p>
                                        <div className="flex items-center space-x-2 mt-1">
                                            <span className="text-xs text-gray-500">
                                                {Math.round(document.size / 1024)} KB
                                            </span>
                                            <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${document.status === 'completed' ? 'bg-green-100 text-green-800' :
                                                    document.status === 'processing' ? 'bg-blue-100 text-blue-800' :
                                                        document.status === 'failed' ? 'bg-red-100 text-red-800' :
                                                            'bg-gray-100 text-gray-800'
                                                }`}>
                                                {document.status === 'completed' && <CheckCircleIcon className="w-3 h-3 mr-1" />}
                                                {document.status === 'failed' && <AlertCircleIcon className="w-3 h-3 mr-1" />}
                                                <span className="capitalize">{document.status}</span>
                                            </span>
                                            <span className="text-xs text-gray-500">
                                                {new Date(document.uploadedAt).toLocaleDateString()}
                                            </span>
                                        </div>
                                    </div>
                                </div>

                                <div className="flex items-center space-x-2">
                                    {document.status === 'completed' && (
                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            onClick={() => {
                                                // Create a mock UploadedFile for preview
                                                const mockFile = new File([''], document.name);
                                                const uploadedFile: UploadedFile = {
                                                    id: document.id || '',
                                                    file: mockFile,
                                                    type: document.type,
                                                    status: 'completed'
                                                };
                                                setPreviewFile(uploadedFile);
                                                setPreviewContent(document.content || null);
                                            }}
                                            className="text-blue-600 hover:text-blue-700"
                                        >
                                            Preview
                                        </Button>
                                    )}

                                    {document.status === 'failed' && (
                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            onClick={() => handleReprocessDocument(document.id!)}
                                            className="text-yellow-600 hover:text-yellow-700"
                                        >
                                            Retry
                                        </Button>
                                    )}

                                    <Button
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => handleDeleteDocument(document.id!)}
                                        className="text-red-600 hover:text-red-700"
                                    >
                                        Delete
                                    </Button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Document Preview Modal */}
            {previewFile && (
                <DocumentPreview
                    file={previewFile}
                    content={previewContent}
                    onClose={closePreview}
                    onReprocess={
                        previewFile.id && existingDocuments.find(d => d.id === previewFile.id)
                            ? () => handleReprocessDocument(previewFile.id)
                            : undefined
                    }
                />
            )}
        </div>
    );
};