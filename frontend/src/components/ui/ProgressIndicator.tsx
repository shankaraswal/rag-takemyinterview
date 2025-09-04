import React from 'react';
import { clsx } from 'clsx';
import { CheckIcon } from 'lucide-react';

interface Step {
    id: string;
    title: string;
    description?: string;
}

interface ProgressIndicatorProps {
    steps: Step[];
    currentStep: string;
    completedSteps: string[];
    onStepClick?: (stepId: string) => void;
    className?: string;
}

export const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({
    steps,
    currentStep,
    completedSteps,
    onStepClick,
    className
}) => {
    const currentStepIndex = steps.findIndex(step => step.id === currentStep);

    return (
        <nav className={clsx('mb-8', className)}>
            <ol className="flex items-center justify-between">
                {steps.map((step, index) => {
                    const isCompleted = completedSteps.includes(step.id);
                    const isCurrent = step.id === currentStep;
                    const isClickable = onStepClick && (isCompleted || index <= currentStepIndex);

                    return (
                        <li key={step.id} className="flex-1 relative">
                            {/* Connector line */}
                            {index < steps.length - 1 && (
                                <div
                                    className={clsx(
                                        'absolute top-4 left-1/2 w-full h-0.5 -translate-y-1/2',
                                        isCompleted || (index < currentStepIndex)
                                            ? 'bg-blue-600'
                                            : 'bg-gray-200'
                                    )}
                                    style={{ left: '50%', right: '-50%' }}
                                />
                            )}

                            {/* Step content */}
                            <div
                                className={clsx(
                                    'relative flex flex-col items-center group',
                                    isClickable && 'cursor-pointer'
                                )}
                                onClick={() => isClickable && onStepClick?.(step.id)}
                            >
                                {/* Step circle */}
                                <div
                                    className={clsx(
                                        'flex items-center justify-center w-8 h-8 rounded-full border-2 transition-colors',
                                        isCompleted
                                            ? 'bg-blue-600 border-blue-600 text-white'
                                            : isCurrent
                                                ? 'bg-white border-blue-600 text-blue-600'
                                                : 'bg-white border-gray-300 text-gray-500',
                                        isClickable && 'group-hover:border-blue-500'
                                    )}
                                >
                                    {isCompleted ? (
                                        <CheckIcon className="w-5 h-5" />
                                    ) : (
                                        <span className="text-sm font-medium">{index + 1}</span>
                                    )}
                                </div>

                                {/* Step title */}
                                <div className="mt-2 text-center">
                                    <div
                                        className={clsx(
                                            'text-sm font-medium',
                                            isCurrent
                                                ? 'text-blue-600'
                                                : isCompleted
                                                    ? 'text-gray-900'
                                                    : 'text-gray-500'
                                        )}
                                    >
                                        {step.title}
                                    </div>
                                    {step.description && (
                                        <div className="text-xs text-gray-500 mt-1">
                                            {step.description}
                                        </div>
                                    )}
                                </div>
                            </div>
                        </li>
                    );
                })}
            </ol>
        </nav>
    );
};