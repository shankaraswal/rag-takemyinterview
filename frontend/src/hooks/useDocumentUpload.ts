import { useState, useCallback } from 'react';
import { UploadedFile } from '../components/upload/FileUpload';
import { DocumentType, Document, ProcessingStatus } from '../types';

interface UploadProgress {
    fileId: string;
    progress: number;
    status: 'uploading' | 'processing' | 'completed' | 'error';
    error?: string;
}

interface UseDocumentUploadOptions {
    profileId: string;
    onUploadComplete?: (document: Document) => void;
    onUploadError?: (error: string) => void;
    pollInterval?: number; // milliseconds
}

export const useDocumentUpload = ({
    profileId,
    onUploadComplete,
    onUploadError,
    pollInterval = 2000
}: UseDocumentUploadOptions) => {
    const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
    const [isUploading, setIsUploading] = useState(false);

    const uploadDocument = useCallback(async (
        file: File,
        documentType: DocumentType
    ): Promise<string> => {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('profile_id', profileId);
        formData.append('document_type', documentType);

        const response = await fetch('/api/documents/upload', {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Upload failed');
        }

        const result = await response.json();
        return result.data.id;
    }, [profileId]);

    const pollDocumentStatus = useCallback(async (documentId: string): Promise<Document> => {
        const response = await fetch(`/api/documents/${documentId}`);

        if (!response.ok) {
            throw new Error('Failed to fetch document status');
        }

        const result = await response.json();
        return result.data;
    }, []);

    const startStatusPolling = useCallback((documentId: string, fileId: string) => {
        const poll = async () => {
            try {
                const document = await pollDocumentStatus(documentId);

                setUploadedFiles(prev => prev.map(file =>
                    file.id === fileId
                        ? {
                            ...file,
                            status: document.status === ProcessingStatus.COMPLETED ? 'completed' :
                                document.status === ProcessingStatus.FAILED ? 'error' :
                                    document.status === ProcessingStatus.PROCESSING ? 'processing' : 'uploading',
                            progress: document.status === ProcessingStatus.COMPLETED ? 100 :
                                document.status === ProcessingStatus.PROCESSING ? 75 : 50,
                            error: document.status === ProcessingStatus.FAILED ? 'Processing failed' : undefined
                        }
                        : file
                ));

                if (document.status === ProcessingStatus.COMPLETED) {
                    onUploadComplete?.(document);
                    return; // Stop polling
                } else if (document.status === ProcessingStatus.FAILED) {
                    onUploadError?.('Document processing failed');
                    return; // Stop polling
                }

                // Continue polling if still processing
                if (document.status === ProcessingStatus.PROCESSING || document.status === ProcessingStatus.PENDING) {
                    setTimeout(poll, pollInterval);
                }
            } catch (error) {
                console.error('Status polling error:', error);
                setUploadedFiles(prev => prev.map(file =>
                    file.id === fileId
                        ? { ...file, status: 'error', error: 'Failed to check status' }
                        : file
                ));
            }
        };

        // Start polling after a short delay
        setTimeout(poll, 1000);
    }, [pollDocumentStatus, onUploadComplete, onUploadError, pollInterval]);

    const handleFilesSelected = useCallback(async (newFiles: UploadedFile[]) => {
        setIsUploading(true);

        // Add files to state immediately
        setUploadedFiles(prev => [...prev, ...newFiles]);

        // Upload each file
        for (const uploadedFile of newFiles) {
            try {
                // Update status to uploading
                setUploadedFiles(prev => prev.map(file =>
                    file.id === uploadedFile.id
                        ? { ...file, status: 'uploading', progress: 0 }
                        : file
                ));

                // Simulate upload progress
                const progressInterval = setInterval(() => {
                    setUploadedFiles(prev => prev.map(file =>
                        file.id === uploadedFile.id && file.status === 'uploading'
                            ? { ...file, progress: Math.min((file.progress || 0) + 10, 90) }
                            : file
                    ));
                }, 200);

                // Upload file
                const documentId = await uploadDocument(uploadedFile.file, uploadedFile.type);

                clearInterval(progressInterval);

                // Update to processing status
                setUploadedFiles(prev => prev.map(file =>
                    file.id === uploadedFile.id
                        ? { ...file, status: 'processing', progress: 95 }
                        : file
                ));

                // Start polling for status
                startStatusPolling(documentId, uploadedFile.id);

            } catch (error) {
                console.error('Upload error:', error);
                setUploadedFiles(prev => prev.map(file =>
                    file.id === uploadedFile.id
                        ? {
                            ...file,
                            status: 'error',
                            error: error instanceof Error ? error.message : 'Upload failed'
                        }
                        : file
                ));
                onUploadError?.(error instanceof Error ? error.message : 'Upload failed');
            }
        }

        setIsUploading(false);
    }, [uploadDocument, startStatusPolling, onUploadError]);

    const handleFileRemove = useCallback((fileId: string) => {
        setUploadedFiles(prev => prev.filter(file => file.id !== fileId));
    }, []);

    const handleFilePreview = useCallback(async (file: UploadedFile) => {
        // This would open the document preview modal
        // Implementation depends on how you want to handle the preview
        console.log('Preview file:', file);
    }, []);

    const getDocumentsByProfile = useCallback(async (): Promise<Document[]> => {
        try {
            const response = await fetch(`/api/documents/profile/${profileId}`);

            if (!response.ok) {
                throw new Error('Failed to fetch documents');
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error fetching documents:', error);
            throw error;
        }
    }, [profileId]);

    const deleteDocument = useCallback(async (documentId: string): Promise<void> => {
        try {
            const response = await fetch(`/api/documents/${documentId}`, {
                method: 'DELETE',
            });

            if (!response.ok) {
                throw new Error('Failed to delete document');
            }

            // Remove from local state if it exists
            setUploadedFiles(prev => prev.filter(file => file.id !== documentId));
        } catch (error) {
            console.error('Error deleting document:', error);
            throw error;
        }
    }, []);

    const reprocessDocument = useCallback(async (documentId: string): Promise<void> => {
        try {
            const response = await fetch(`/api/documents/${documentId}/reprocess`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    document_id: documentId,
                    extract_entities: true,
                    generate_chunks: true,
                    chunk_size: 500,
                    chunk_overlap: 50,
                    generate_summary: true
                }),
            });

            if (!response.ok) {
                throw new Error('Failed to reprocess document');
            }

            // Update local state to show processing
            setUploadedFiles(prev => prev.map(file =>
                file.id === documentId
                    ? { ...file, status: 'processing', progress: 0 }
                    : file
            ));

            // Start polling for new status
            startStatusPolling(documentId, documentId);
        } catch (error) {
            console.error('Error reprocessing document:', error);
            throw error;
        }
    }, [startStatusPolling]);

    return {
        uploadedFiles,
        isUploading,
        handleFilesSelected,
        handleFileRemove,
        handleFilePreview,
        getDocumentsByProfile,
        deleteDocument,
        reprocessDocument
    };
};