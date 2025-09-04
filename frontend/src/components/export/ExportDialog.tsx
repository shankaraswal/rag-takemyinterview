import React, { useState, useEffect } from 'react';
import { clsx } from 'clsx';
import {
    Download,
    FileText,
    File,
    Code,
    X,
    Settings,
    Info,
    CheckCircle,
    AlertCircle
} from 'lucide-react';
import { Button } from '../ui/Button';
import exportService, { ExportOptions, ExportFormats } from '../../services/exportService';

interface ExportDialogProps {
    isOpen: boolean;
    onClose: () => void;
    questionSetId: string;
    questionSetTitle?: string;
    className?: string;
}

interface ExportState {
    loading: boolean;
    error: string | null;
    success: string | null;
    formats: ExportFormats | null;
}

export const ExportDialog: React.FC<ExportDialogProps> = ({
    isOpen,
    onClose,
    questionSetId,
    questionSetTitle = 'Interview Questions',
    className
}) => {
    const [state, setState] = useState<ExportState>({
        loading: false,
        error: null,
        success: null,
        formats: null
    });

    const [options, setOptions] = useState<ExportOptions>({
        includeAnswers: false,
        includeRationale: true,
        includeMetadata: true
    });

    const [showAdvanced, setShowAdvanced] = useState(false);

    useEffect(() => {
        if (isOpen && !state.formats) {
            loadExportFormats();
        }
    }, [isOpen, state.formats]);

    const loadExportFormats = async () => {
        try {
            setState(prev => ({ ...prev, loading: true, error: null }));
            const formats = await exportService.getExportFormats();
            setState(prev => ({ ...prev, formats, loading: false }));
        } catch (error) {
            setState(prev => ({
                ...prev,
                error: 'Failed to load export formats',
                loading: false
            }));
        }
    };

    const handleExport = async (format: 'pdf' | 'docx' | 'json') => {
        try {
            setState(prev => ({ ...prev, loading: true, error: null, success: null }));

            switch (format) {
                case 'pdf':
                    await exportService.exportToPdf(questionSetId, options);
                    break;
                case 'docx':
                    await exportService.exportToDocx(questionSetId, options);
                    break;
                case 'json':
                    await exportService.exportToJson(questionSetId, options);
                    break;
            }

            setState(prev => ({
                ...prev,
                loading: false,
                success: `Successfully exported as ${format.toUpperCase()}`
            }));

            // Auto-close after success
            setTimeout(() => {
                onClose();
            }, 2000);

        } catch (error) {
            setState(prev => ({
                ...prev,
                loading: false,
                error: `Failed to export as ${format.toUpperCase()}: ${error instanceof Error ? error.message : 'Unknown error'}`
            }));
        }
    };

    const handleOptionChange = (key: keyof ExportOptions, value: boolean) => {
        setOptions(prev => ({ ...prev, [key]: value }));
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className={clsx(
                'bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto',
                className
            )}>
                {/* Header */}
                <div className="flex items-center justify-between p-6 border-b border-gray-200">
                    <div>
                        <h2 className="text-xl font-semibold text-gray-900">Export Questions</h2>
                        <p className="text-sm text-gray-500 mt-1">{questionSetTitle}</p>
                    </div>
                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={onClose}
                        className="text-gray-400 hover:text-gray-600"
                        aria-label="Close dialog"
                    >
                        <X className="w-5 h-5" />
                    </Button>
                </div>

                {/* Content */}
                <div className="p-6">
                    {/* Status Messages */}
                    {state.error && (
                        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-center">
                            <AlertCircle className="w-5 h-5 text-red-500 mr-2" />
                            <span className="text-red-700 text-sm">{state.error}</span>
                        </div>
                    )}

                    {state.success && (
                        <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-md flex items-center">
                            <CheckCircle className="w-5 h-5 text-green-500 mr-2" />
                            <span className="text-green-700 text-sm">{state.success}</span>
                        </div>
                    )}

                    {/* Export Formats */}
                    <div className="space-y-4">
                        <h3 className="text-lg font-medium text-gray-900">Choose Export Format</h3>

                        {state.loading && !state.formats ? (
                            <div className="flex items-center justify-center py-8">
                                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                            </div>
                        ) : (
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                {/* PDF Export */}
                                <div className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 transition-colors">
                                    <div className="flex items-center mb-3">
                                        <FileText className="w-6 h-6 text-red-500 mr-2" />
                                        <div>
                                            <h4 className="font-medium text-gray-900">PDF</h4>
                                            <p className="text-xs text-gray-500">Professional layout</p>
                                        </div>
                                    </div>
                                    <p className="text-sm text-gray-600 mb-3">
                                        Perfect for printing and sharing. Includes formatted layout with proper styling.
                                    </p>
                                    <Button
                                        onClick={() => handleExport('pdf')}
                                        disabled={state.loading}
                                        className="w-full"
                                        size="sm"
                                    >
                                        <Download className="w-4 h-4 mr-1" />
                                        Export PDF
                                    </Button>
                                </div>

                                {/* DOCX Export */}
                                <div className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 transition-colors">
                                    <div className="flex items-center mb-3">
                                        <File className="w-6 h-6 text-blue-500 mr-2" />
                                        <div>
                                            <h4 className="font-medium text-gray-900">Word</h4>
                                            <p className="text-xs text-gray-500">Editable document</p>
                                        </div>
                                    </div>
                                    <p className="text-sm text-gray-600 mb-3">
                                        Editable format for customization. Great for collaboration and modifications.
                                    </p>
                                    <Button
                                        onClick={() => handleExport('docx')}
                                        disabled={state.loading}
                                        className="w-full"
                                        size="sm"
                                    >
                                        <Download className="w-4 h-4 mr-1" />
                                        Export Word
                                    </Button>
                                </div>

                                {/* JSON Export */}
                                <div className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 transition-colors">
                                    <div className="flex items-center mb-3">
                                        <Code className="w-6 h-6 text-green-500 mr-2" />
                                        <div>
                                            <h4 className="font-medium text-gray-900">JSON</h4>
                                            <p className="text-xs text-gray-500">Structured data</p>
                                        </div>
                                    </div>
                                    <p className="text-sm text-gray-600 mb-3">
                                        Raw data format for integration and backup. Includes all metadata.
                                    </p>
                                    <Button
                                        onClick={() => handleExport('json')}
                                        disabled={state.loading}
                                        className="w-full"
                                        size="sm"
                                    >
                                        <Download className="w-4 h-4 mr-1" />
                                        Export JSON
                                    </Button>
                                </div>
                            </div>
                        )}

                        {/* Advanced Options */}
                        <div className="border-t border-gray-200 pt-4">
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => setShowAdvanced(!showAdvanced)}
                                className="flex items-center text-gray-600 hover:text-gray-900"
                            >
                                <Settings className="w-4 h-4 mr-1" />
                                Advanced Options
                            </Button>

                            {showAdvanced && (
                                <div className="mt-4 space-y-3 bg-gray-50 p-4 rounded-lg">
                                    <div className="flex items-center justify-between">
                                        <div>
                                            <label className="text-sm font-medium text-gray-700">
                                                Include Suggested Answers
                                            </label>
                                            <p className="text-xs text-gray-500">
                                                Add suggested answers to questions (PDF/Word only)
                                            </p>
                                        </div>
                                        <input
                                            type="checkbox"
                                            checked={options.includeAnswers}
                                            onChange={(e) => handleOptionChange('includeAnswers', e.target.checked)}
                                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                        />
                                    </div>

                                    <div className="flex items-center justify-between">
                                        <div>
                                            <label className="text-sm font-medium text-gray-700">
                                                Include Question Rationale
                                            </label>
                                            <p className="text-xs text-gray-500">
                                                Add explanation for why each question was generated
                                            </p>
                                        </div>
                                        <input
                                            type="checkbox"
                                            checked={options.includeRationale}
                                            onChange={(e) => handleOptionChange('includeRationale', e.target.checked)}
                                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                        />
                                    </div>

                                    <div className="flex items-center justify-between">
                                        <div>
                                            <label className="text-sm font-medium text-gray-700">
                                                Include Metadata
                                            </label>
                                            <p className="text-xs text-gray-500">
                                                Add export metadata and statistics (JSON only)
                                            </p>
                                        </div>
                                        <input
                                            type="checkbox"
                                            checked={options.includeMetadata}
                                            onChange={(e) => handleOptionChange('includeMetadata', e.target.checked)}
                                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                        />
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Format Information */}
                        {state.formats && (
                            <div className="border-t border-gray-200 pt-4">
                                <div className="flex items-center mb-2">
                                    <Info className="w-4 h-4 text-blue-500 mr-1" />
                                    <span className="text-sm font-medium text-gray-700">Format Details</span>
                                </div>
                                <div className="text-xs text-gray-600 space-y-1">
                                    <p><strong>PDF:</strong> {state.formats.pdf.description}</p>
                                    <p><strong>Word:</strong> {state.formats.docx.description}</p>
                                    <p><strong>JSON:</strong> {state.formats.json.description}</p>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Footer */}
                <div className="flex items-center justify-end gap-3 p-6 border-t border-gray-200 bg-gray-50">
                    <Button
                        variant="outline"
                        onClick={onClose}
                        disabled={state.loading}
                    >
                        Cancel
                    </Button>
                </div>
            </div>
        </div>
    );
};