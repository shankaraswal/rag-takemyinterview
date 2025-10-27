import React, { useState, useCallback } from 'react';
import { EnhancedFileUpload, EnhancedUploadedFile } from '../components/upload/EnhancedFileUpload';
import { DocumentPreview } from '../components/upload/DocumentPreview';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { DocumentContent } from '../types';

export function DocumentsPage() {
    const [uploadedFiles, setUploadedFiles] = useState<EnhancedUploadedFile[]>([]);
    const [previewFile, setPreviewFile] = useState<EnhancedUploadedFile | null>(null);
    const [previewContent, setPreviewContent] = useState<DocumentContent | null>(null);

    const handleFilesSelected = useCallback((newFiles: EnhancedUploadedFile[]) => {
        setUploadedFiles(prev => [...prev, ...newFiles]);

        // Simulate file processing
        newFiles.forEach(file => {
            setTimeout(() => {
                setUploadedFiles(prev => prev.map(f =>
                    f.id === file.id
                        ? { ...f, status: 'uploading', progress: 25 }
                        : f
                ));
            }, 500);

            setTimeout(() => {
                setUploadedFiles(prev => prev.map(f =>
                    f.id === file.id
                        ? { ...f, status: 'processing', progress: 75 }
                        : f
                ));
            }, 1500);

            setTimeout(() => {
                setUploadedFiles(prev => prev.map(f =>
                    f.id === file.id
                        ? { ...f, status: 'completed', progress: 100 }
                        : f
                ));
            }, 3000);
        });
    }, []);

    const handleFileRemove = useCallback((fileId: string) => {
        setUploadedFiles(prev => prev.filter(f => f.id !== fileId));
    }, []);

    const handleFilePreview = useCallback((file: EnhancedUploadedFile) => {
        setPreviewFile(file);
        // In a real app, this would fetch the processed content from the API
        setPreviewContent({
            rawText: `This is a preview of ${file.file.name}.\n\nContent would be extracted and displayed here after processing.`,
            extractedEntities: [],
            chunks: []
        });
    }, []);

    const handleFileUpdate = useCallback((fileId: string, updates: Partial<EnhancedUploadedFile>) => {
        setUploadedFiles(prev => prev.map(f =>
            f.id === fileId ? { ...f, ...updates } : f
        ));
    }, []);

    const handleClosePreview = useCallback(() => {
        setPreviewFile(null);
        setPreviewContent(null);
    }, []);

    return (
        <div className="max-w-6xl mx-auto">
            <div className="mb-8">
                <h1 className="text-3xl font-bold mb-4">Upload Documents</h1>
                <p className="text-gray-600 text-lg">
                    Upload your resume, cover letters, portfolios, and other relevant documents.
                    Our AI will analyze them to generate personalized interview questions.
                </p>
            </div>

            {/* Upload Statistics */}
            {uploadedFiles.length > 0 && (
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
                    <Card className="p-4">
                        <div className="text-2xl font-bold text-blue-600">
                            {uploadedFiles.length}
                        </div>
                        <div className="text-sm text-gray-600">Total Files</div>
                    </Card>
                    <Card className="p-4">
                        <div className="text-2xl font-bold text-green-600">
                            {uploadedFiles.filter(f => f.status === 'completed').length}
                        </div>
                        <div className="text-sm text-gray-600">Processed</div>
                    </Card>
                    <Card className="p-4">
                        <div className="text-2xl font-bold text-yellow-600">
                            {uploadedFiles.filter(f => f.status === 'processing' || f.status === 'uploading').length}
                        </div>
                        <div className="text-sm text-gray-600">Processing</div>
                    </Card>
                    <Card className="p-4">
                        <div className="text-2xl font-bold text-red-600">
                            {uploadedFiles.filter(f => f.status === 'error').length}
                        </div>
                        <div className="text-sm text-gray-600">Failed</div>
                    </Card>
                </div>
            )}

            {/* Enhanced File Upload Component */}
            <Card className="p-6">
                <EnhancedFileUpload
                    onFilesSelected={handleFilesSelected}
                    onFileRemove={handleFileRemove}
                    onFilePreview={handleFilePreview}
                    onFileUpdate={handleFileUpdate}
                    uploadedFiles={uploadedFiles}
                    showBulkActions={true}
                    showFileOrganization={true}
                    config={{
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
                            'image/webp'
                        ]
                    }}
                />
            </Card>

            {/* Next Steps */}
            {uploadedFiles.filter(f => f.status === 'completed').length > 0 && (
                <Card className="p-6 mt-8 bg-blue-50 border-blue-200">
                    <h3 className="text-lg font-semibold text-blue-900 mb-2">
                        Ready for Question Generation!
                    </h3>
                    <p className="text-blue-800 mb-4">
                        You have {uploadedFiles.filter(f => f.status === 'completed').length} processed document(s).
                        Complete your profile assessment to generate personalized interview questions.
                    </p>
                    <div className="flex gap-3">
                        <Button
                            onClick={() => window.location.href = '/assessment'}
                            className="bg-blue-600 hover:bg-blue-700"
                        >
                            Complete Assessment
                        </Button>
                        <Button
                            variant="outline"
                            onClick={() => window.location.href = '/questions'}
                            className="border-blue-300 text-blue-700 hover:bg-blue-100"
                        >
                            View Questions
                        </Button>
                    </div>
                </Card>
            )}

            {/* Document Preview Modal */}
            {previewFile && (
                <DocumentPreview
                    file={previewFile}
                    content={previewContent}
                    onClose={handleClosePreview}
                />
            )}
        </div>
    );
}