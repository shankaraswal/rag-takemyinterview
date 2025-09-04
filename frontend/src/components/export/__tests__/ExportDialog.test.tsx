import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { ExportDialog } from '../ExportDialog';
import exportService from '../../../services/exportService';

// Mock the export service
vi.mock('../../../services/exportService', () => ({
    default: {
        getExportFormats: vi.fn(),
        exportToPdf: vi.fn(),
        exportToDocx: vi.fn(),
        exportToJson: vi.fn(),
    },
}));

const mockExportService = exportService as any;

describe('ExportDialog', () => {
    const defaultProps = {
        isOpen: true,
        onClose: vi.fn(),
        questionSetId: 'test-question-set-123',
        questionSetTitle: 'Test Interview Questions',
    };

    const mockFormats = {
        pdf: {
            name: 'PDF',
            description: 'Portable Document Format with professional layout',
            mimeType: 'application/pdf',
            supportsAnswers: true,
            supportsRationale: true,
            supportsMetadata: false,
            useCases: ['printing', 'sharing', 'archiving'],
        },
        docx: {
            name: 'Word Document',
            description: 'Microsoft Word format for editing and collaboration',
            mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            supportsAnswers: true,
            supportsRationale: true,
            supportsMetadata: false,
            useCases: ['editing', 'collaboration', 'customization'],
        },
        json: {
            name: 'JSON',
            description: 'Structured data format for programmatic access',
            mimeType: 'application/json',
            supportsAnswers: true,
            supportsRationale: true,
            supportsMetadata: true,
            useCases: ['data_portability', 'integration', 'backup'],
        },
    };

    beforeEach(() => {
        vi.clearAllMocks();
        mockExportService.getExportFormats.mockResolvedValue(mockFormats);
    });

    it('renders when open', () => {
        render(<ExportDialog {...defaultProps} />);

        expect(screen.getByText('Export Questions')).toBeInTheDocument();
        expect(screen.getByText('Test Interview Questions')).toBeInTheDocument();
    });

    it('does not render when closed', () => {
        render(<ExportDialog {...defaultProps} isOpen={false} />);

        expect(screen.queryByText('Export Questions')).not.toBeInTheDocument();
    });

    it('loads export formats on open', async () => {
        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(mockExportService.getExportFormats).toHaveBeenCalled();
        });

        expect(screen.getByText('PDF')).toBeInTheDocument();
        expect(screen.getByText('Word')).toBeInTheDocument();
        expect(screen.getByText('JSON')).toBeInTheDocument();
    });

    it('shows loading state while fetching formats', () => {
        mockExportService.getExportFormats.mockImplementation(
            () => new Promise(resolve => setTimeout(resolve, 1000))
        );

        render(<ExportDialog {...defaultProps} />);

        expect(screen.getByRole('status')).toBeInTheDocument(); // Loading spinner
    });

    it('handles export format loading error', async () => {
        mockExportService.getExportFormats.mockRejectedValue(new Error('Network error'));

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText(/Failed to load export formats/)).toBeInTheDocument();
        });
    });

    it('exports PDF when PDF button is clicked', async () => {
        mockExportService.exportToPdf.mockResolvedValue(undefined);

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Export PDF')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export PDF'));

        await waitFor(() => {
            expect(mockExportService.exportToPdf).toHaveBeenCalledWith(
                'test-question-set-123',
                {
                    includeAnswers: false,
                    includeRationale: true,
                    includeMetadata: true,
                }
            );
        });
    });

    it('exports DOCX when Word button is clicked', async () => {
        mockExportService.exportToDocx.mockResolvedValue(undefined);

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Export Word')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export Word'));

        await waitFor(() => {
            expect(mockExportService.exportToDocx).toHaveBeenCalledWith(
                'test-question-set-123',
                {
                    includeAnswers: false,
                    includeRationale: true,
                    includeMetadata: true,
                }
            );
        });
    });

    it('exports JSON when JSON button is clicked', async () => {
        mockExportService.exportToJson.mockResolvedValue({ data: 'test' });

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Export JSON')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export JSON'));

        await waitFor(() => {
            expect(mockExportService.exportToJson).toHaveBeenCalledWith(
                'test-question-set-123',
                {
                    includeAnswers: false,
                    includeRationale: true,
                    includeMetadata: true,
                }
            );
        });
    });

    it('shows advanced options when toggled', async () => {
        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Advanced Options')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Advanced Options'));

        expect(screen.getByText('Include Suggested Answers')).toBeInTheDocument();
        expect(screen.getByText('Include Question Rationale')).toBeInTheDocument();
        expect(screen.getByText('Include Metadata')).toBeInTheDocument();
    });

    it('updates export options when checkboxes are changed', async () => {
        mockExportService.exportToPdf.mockResolvedValue(undefined);

        render(<ExportDialog {...defaultProps} />);

        // Open advanced options
        await waitFor(() => {
            expect(screen.getByText('Advanced Options')).toBeInTheDocument();
        });
        fireEvent.click(screen.getByText('Advanced Options'));

        // Toggle include answers
        const includeAnswersCheckbox = screen.getByRole('checkbox', { name: /Include Suggested Answers/ });
        fireEvent.click(includeAnswersCheckbox);

        // Export PDF
        await waitFor(() => {
            expect(screen.getByText('Export PDF')).toBeInTheDocument();
        });
        fireEvent.click(screen.getByText('Export PDF'));

        await waitFor(() => {
            expect(mockExportService.exportToPdf).toHaveBeenCalledWith(
                'test-question-set-123',
                {
                    includeAnswers: true, // Should be true now
                    includeRationale: true,
                    includeMetadata: true,
                }
            );
        });
    });

    it('shows success message after successful export', async () => {
        mockExportService.exportToPdf.mockResolvedValue(undefined);

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Export PDF')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export PDF'));

        await waitFor(() => {
            expect(screen.getByText('Successfully exported as PDF')).toBeInTheDocument();
        });
    });

    it('shows error message when export fails', async () => {
        mockExportService.exportToPdf.mockRejectedValue(new Error('Export failed'));

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Export PDF')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export PDF'));

        await waitFor(() => {
            expect(screen.getByText(/Failed to export as PDF/)).toBeInTheDocument();
        });
    });

    it('closes dialog when close button is clicked', () => {
        const onClose = vi.fn();
        render(<ExportDialog {...defaultProps} onClose={onClose} />);

        fireEvent.click(screen.getByRole('button', { name: /close/i }));

        expect(onClose).toHaveBeenCalled();
    });

    it('closes dialog when cancel button is clicked', () => {
        const onClose = vi.fn();
        render(<ExportDialog {...defaultProps} onClose={onClose} />);

        fireEvent.click(screen.getByText('Cancel'));

        expect(onClose).toHaveBeenCalled();
    });

    it('disables buttons during export', async () => {
        mockExportService.exportToPdf.mockImplementation(
            () => new Promise(resolve => setTimeout(resolve, 1000))
        );

        render(<ExportDialog {...defaultProps} />);

        await waitFor(() => {
            expect(screen.getByText('Export PDF')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export PDF'));

        // Buttons should be disabled during export
        expect(screen.getByText('Export PDF')).toBeDisabled();
        expect(screen.getByText('Export Word')).toBeDisabled();
        expect(screen.getByText('Export JSON')).toBeDisabled();
        expect(screen.getByText('Cancel')).toBeDisabled();
    });

    it('auto-closes after successful export', async () => {
        vi.useFakeTimers();
        mockExportService.exportToPdf.mockResolvedValue(undefined);
        const onClose = vi.fn();

        render(<ExportDialog {...defaultProps} onClose={onClose} />);

        await waitFor(() => {
            expect(screen.getByText('Export PDF')).toBeInTheDocument();
        });

        fireEvent.click(screen.getByText('Export PDF'));

        await waitFor(() => {
            expect(screen.getByText('Successfully exported as PDF')).toBeInTheDocument();
        });

        // Fast-forward time
        vi.advanceTimersByTime(2000);

        expect(onClose).toHaveBeenCalled();

        vi.useRealTimers();
    });
});