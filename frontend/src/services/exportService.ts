/**
 * Export service for downloading questionnaires in various formats
 */

export interface ExportOptions {
    includeAnswers?: boolean;
    includeRationale?: boolean;
    includeMetadata?: boolean;
}

export interface ExportFormat {
    name: string;
    description: string;
    mimeType: string;
    supportsAnswers: boolean;
    supportsRationale: boolean;
    supportsMetadata: boolean;
    useCases: string[];
}

export interface ExportFormats {
    pdf: ExportFormat;
    docx: ExportFormat;
    json: ExportFormat;
}

class ExportService {
    private baseUrl: string;

    constructor(baseUrl: string = '/api/v1/export') {
        this.baseUrl = baseUrl;
    }

    /**
     * Get available export formats and their capabilities
     */
    async getExportFormats(): Promise<ExportFormats> {
        try {
            const response = await fetch(`${this.baseUrl}/formats`);

            if (!response.ok) {
                throw new Error(`Failed to get export formats: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data.formats;
        } catch (error) {
            console.error('Error getting export formats:', error);
            throw error;
        }
    }

    /**
     * Export questionnaire to PDF format
     */
    async exportToPdf(
        questionSetId: string,
        options: ExportOptions = {}
    ): Promise<void> {
        try {
            const params = new URLSearchParams();

            if (options.includeAnswers !== undefined) {
                params.append('include_answers', options.includeAnswers.toString());
            }

            if (options.includeRationale !== undefined) {
                params.append('include_rationale', options.includeRationale.toString());
            }

            const url = `${this.baseUrl}/questionnaire/${questionSetId}/pdf?${params.toString()}`;

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`Failed to export PDF: ${response.statusText}`);
            }

            // Get filename from response headers
            const contentDisposition = response.headers.get('Content-Disposition');
            const filename = this.extractFilename(contentDisposition) ||
                `interview_questions_${questionSetId.slice(0, 8)}.pdf`;

            // Download the file
            const blob = await response.blob();
            this.downloadBlob(blob, filename);

        } catch (error) {
            console.error('Error exporting to PDF:', error);
            throw error;
        }
    }

    /**
     * Export questionnaire to Word document format
     */
    async exportToDocx(
        questionSetId: string,
        options: ExportOptions = {}
    ): Promise<void> {
        try {
            const params = new URLSearchParams();

            if (options.includeAnswers !== undefined) {
                params.append('include_answers', options.includeAnswers.toString());
            }

            if (options.includeRationale !== undefined) {
                params.append('include_rationale', options.includeRationale.toString());
            }

            const url = `${this.baseUrl}/questionnaire/${questionSetId}/docx?${params.toString()}`;

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`Failed to export DOCX: ${response.statusText}`);
            }

            // Get filename from response headers
            const contentDisposition = response.headers.get('Content-Disposition');
            const filename = this.extractFilename(contentDisposition) ||
                `interview_questions_${questionSetId.slice(0, 8)}.docx`;

            // Download the file
            const blob = await response.blob();
            this.downloadBlob(blob, filename);

        } catch (error) {
            console.error('Error exporting to DOCX:', error);
            throw error;
        }
    }

    /**
     * Export questionnaire to JSON format
     */
    async exportToJson(
        questionSetId: string,
        options: ExportOptions = {}
    ): Promise<any> {
        try {
            const params = new URLSearchParams();

            if (options.includeMetadata !== undefined) {
                params.append('include_metadata', options.includeMetadata.toString());
            }

            const url = `${this.baseUrl}/questionnaire/${questionSetId}/json?${params.toString()}`;

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`Failed to export JSON: ${response.statusText}`);
            }

            const result = await response.json();

            // Download as file
            const jsonString = JSON.stringify(result.data, null, 2);
            const blob = new Blob([jsonString], { type: 'application/json' });
            const filename = `interview_questions_${questionSetId.slice(0, 8)}.json`;

            this.downloadBlob(blob, filename);

            return result.data;

        } catch (error) {
            console.error('Error exporting to JSON:', error);
            throw error;
        }
    }

    /**
     * Export candidate profile to PDF
     */
    async exportProfileToPdf(profileId: string): Promise<void> {
        try {
            const url = `${this.baseUrl}/profile/${profileId}/pdf`;

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`Failed to export profile PDF: ${response.statusText}`);
            }

            // Get filename from response headers
            const contentDisposition = response.headers.get('Content-Disposition');
            const filename = this.extractFilename(contentDisposition) ||
                `candidate_profile_${profileId.slice(0, 8)}.pdf`;

            // Download the file
            const blob = await response.blob();
            this.downloadBlob(blob, filename);

        } catch (error) {
            console.error('Error exporting profile to PDF:', error);
            throw error;
        }
    }

    /**
     * Extract filename from Content-Disposition header
     */
    private extractFilename(contentDisposition: string | null): string | null {
        if (!contentDisposition) return null;

        const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
        if (filenameMatch && filenameMatch[1]) {
            return filenameMatch[1].replace(/['"]/g, '');
        }

        return null;
    }

    /**
     * Download a blob as a file
     */
    private downloadBlob(blob: Blob, filename: string): void {
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');

        link.href = url;
        link.download = filename;
        link.style.display = 'none';

        document.body.appendChild(link);
        link.click();

        // Cleanup
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
    }

    /**
     * Get export statistics for a question set
     */
    async getExportStatistics(questionSetId: string): Promise<any> {
        try {
            const response = await this.exportToJson(questionSetId, { includeMetadata: true });
            return response.statistics;
        } catch (error) {
            console.error('Error getting export statistics:', error);
            throw error;
        }
    }
}

// Create singleton instance
export const exportService = new ExportService();
export default exportService;