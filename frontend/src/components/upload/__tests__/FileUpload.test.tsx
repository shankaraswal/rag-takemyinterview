import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { FileUpload, UploadedFile } from '../FileUpload';
import { DocumentType } from '../../../types';

// Mock react-dropzone
vi.mock('react-dropzone', () => ({
    useDropzone: vi.fn(() => ({
        getRootProps: () => ({ 'data-testid': 'dropzone' }),
        getInputProps: () => ({ 'data-testid': 'file-input' }),
        isDragActive: false,
        isDragReject: false,
        fileRejections: []
    }))
}));

describe('FileUpload', () => {
    const mockOnFilesSelected = vi.fn();
    const mockOnFileRemove = vi.fn();
    const mockOnFilePreview = vi.fn();

    const mockUploadedFiles: UploadedFile[] = [
        {
            id: '1',
            file: new File(['test'], 'test.pdf', { type: 'application/pdf' }),
            type: DocumentType.RESUME,
            status: 'completed',
            progress: 100
        },
        {
            id: '2',
            file: new File(['test'], 'cover.docx', { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' }),
            type: DocumentType.COVER_LETTER,
            status: 'processing',
            progress: 50
        }
    ];

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders upload area correctly', () => {
        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={[]}
            />
        );

        expect(screen.getByText('Upload your documents')).toBeInTheDocument();
        expect(screen.getByText('Drag and drop files here, or click to browse')).toBeInTheDocument();
        expect(screen.getByText('Supported formats: PDF, DOCX, DOC, TXT')).toBeInTheDocument();
    });

    it('displays uploaded files correctly', () => {
        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                onFilePreview={mockOnFilePreview}
                uploadedFiles={mockUploadedFiles}
            />
        );

        expect(screen.getByText('Uploaded Files (2)')).toBeInTheDocument();
        expect(screen.getByText('test.pdf')).toBeInTheDocument();
        expect(screen.getByText('cover.docx')).toBeInTheDocument();
        expect(screen.getByText('Completed')).toBeInTheDocument();
        expect(screen.getByText('Processing')).toBeInTheDocument();
    });

    it('shows progress bar for processing files', () => {
        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={mockUploadedFiles}
            />
        );

        // Check for progress bar (processing file)
        const progressBars = document.querySelectorAll('.bg-blue-600');
        expect(progressBars.length).toBeGreaterThan(0);
    });

    it('calls onFileRemove when remove button is clicked', () => {
        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={mockUploadedFiles}
            />
        );

        const removeButtons = screen.getAllByRole('button');
        const removeButton = removeButtons.find(button =>
            button.querySelector('svg') // TrashIcon
        );

        if (removeButton) {
            fireEvent.click(removeButton);
            expect(mockOnFileRemove).toHaveBeenCalled();
        }
    });

    it('calls onFilePreview when preview button is clicked', () => {
        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                onFilePreview={mockOnFilePreview}
                uploadedFiles={mockUploadedFiles}
            />
        );

        const previewButtons = screen.getAllByRole('button');
        const previewButton = previewButtons.find(button =>
            button.textContent?.includes('Preview') ||
            button.querySelector('svg') // EyeIcon
        );

        if (previewButton) {
            fireEvent.click(previewButton);
            expect(mockOnFilePreview).toHaveBeenCalledWith(mockUploadedFiles[0]);
        }
    });

    it('shows upload limit warning when max files reached', () => {
        const manyFiles = Array.from({ length: 10 }, (_, i) => ({
            id: `${i}`,
            file: new File(['test'], `file${i}.pdf`, { type: 'application/pdf' }),
            type: DocumentType.RESUME,
            status: 'completed' as const,
            progress: 100
        }));

        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={manyFiles}
                maxFiles={10}
            />
        );

        expect(screen.getByText(/You have reached the maximum number of files/)).toBeInTheDocument();
    });

    it('disables upload when disabled prop is true', () => {
        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={[]}
                disabled={true}
            />
        );

        const dropzone = screen.getByTestId('dropzone');
        expect(dropzone).toHaveClass('cursor-not-allowed', 'opacity-50');
    });

    it('displays error message for failed uploads', () => {
        const failedFile: UploadedFile = {
            id: '1',
            file: new File(['test'], 'test.pdf', { type: 'application/pdf' }),
            type: DocumentType.RESUME,
            status: 'error',
            error: 'Upload failed due to network error'
        };

        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={[failedFile]}
            />
        );

        expect(screen.getByText('Upload failed due to network error')).toBeInTheDocument();
    });

    it('formats file sizes correctly', () => {
        const largeFile: UploadedFile = {
            id: '1',
            file: new File(['x'.repeat(1024 * 1024)], 'large.pdf', { type: 'application/pdf' }),
            type: DocumentType.RESUME,
            status: 'completed'
        };

        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={[largeFile]}
            />
        );

        expect(screen.getByText('1 MB')).toBeInTheDocument();
    });

    it('shows correct file type icons', () => {
        const files: UploadedFile[] = [
            {
                id: '1',
                file: new File(['test'], 'test.pdf', { type: 'application/pdf' }),
                type: DocumentType.RESUME,
                status: 'completed'
            },
            {
                id: '2',
                file: new File(['test'], 'test.docx', { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' }),
                type: DocumentType.COVER_LETTER,
                status: 'completed'
            },
            {
                id: '3',
                file: new File(['test'], 'test.txt', { type: 'text/plain' }),
                type: DocumentType.OTHER,
                status: 'completed'
            }
        ];

        render(
            <FileUpload
                onFilesSelected={mockOnFilesSelected}
                onFileRemove={mockOnFileRemove}
                uploadedFiles={files}
            />
        );

        // Check that file icons are displayed (emojis)
        expect(screen.getByText('📄')).toBeInTheDocument(); // PDF
        expect(screen.getByText('📝')).toBeInTheDocument(); // DOCX
        expect(screen.getByText('📃')).toBeInTheDocument(); // TXT
    });
});