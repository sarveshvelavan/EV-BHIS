import React, { useState, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';

const API_URL = '/api/analyze';

const Inspections = () => {
    const navigate = useNavigate();
    const fileInputRef = useRef(null);

    const [selectedFile, setSelectedFile] = useState(null);
    const [uploadStatus, setUploadStatus] = useState('idle'); // idle | uploading | done | error
    const [errorMessage, setErrorMessage] = useState('');
    const [isDragging, setIsDragging] = useState(false);

    // Current step in the stepper (1-based)
    const currentStep = selectedFile ? (uploadStatus === 'done' ? 3 : 2) : 1;

    const handleFileSelect = (file) => {
        if (file && file.name.toLowerCase().endsWith('.csv')) {
            setSelectedFile(file);
            setUploadStatus('idle');
            setErrorMessage('');
        } else {
            setErrorMessage('Only .CSV files are supported.');
        }
    };

    const handleInputChange = (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    };

    // Drag-and-drop handlers
    const handleDragOver = useCallback((e) => {
        e.preventDefault();
        setIsDragging(true);
    }, []);

    const handleDragLeave = useCallback((e) => {
        e.preventDefault();
        setIsDragging(false);
    }, []);

    const handleDrop = useCallback((e) => {
        e.preventDefault();
        setIsDragging(false);
        if (e.dataTransfer.files.length > 0) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    }, []);

    const handleAnalyze = async () => {
        if (!selectedFile) return;

        setUploadStatus('uploading');
        setErrorMessage('');

        try {
            const formData = new FormData();
            formData.append('file', selectedFile);

            const res = await fetch(API_URL, {
                method: 'POST',
                body: formData,
            });

            if (!res.ok) {
                const errorText = await res.text();

                let errorMessage = `Server error (${res.status})`;

                if (errorText && errorText.trim()) {
                    try {
                        const errorJson = JSON.parse(errorText);
                        errorMessage =
                            errorJson.error ||
                            errorJson.message ||
                            errorMessage;
                    } catch {
                        errorMessage =
                            `Server returned ${res.status}: ${res.statusText || 'Error'}`;
                    }
                } else {
                    errorMessage = `Server returned ${res.status}: ${res.statusText || 'Backend connection refused'}. Please ensure Flask backend (python app.py) is running on port 5000.`;
                }

                throw new Error(errorMessage);
            }

            const data = await res.json();

            setUploadStatus('done');

            // Save to inspection history in localStorage
            const historyRecord = {
                id: Date.now().toString(),
                date: new Date().toISOString(),
                fileName: selectedFile.name,
                vehicleId: data.file_name || selectedFile.name,
                healthGrade: data.summary.health_grade || 'Diagnostic',
                healthLabel: data.summary.health_label || 'Diagnostic',
                riskLabel: data.summary.risk_label,
                riskLevel: data.summary.risk_level,
                meanTtf: data.summary.mean_ttf,
                soh: 'N/A',
                confidence: data.summary.confidence,
                dataPoints: data.summary.data_points || data.valid_rows,
                totalRows: data.total_rows,
                inspector: 'Admin',
                status: 'DIAGNOSTIC',
            };

            const existing = JSON.parse(localStorage.getItem('inspectionHistory') || '[]');
            existing.unshift(historyRecord); // newest first
            localStorage.setItem('inspectionHistory', JSON.stringify(existing));

            // Save full analysis data for Dashboard to load on direct nav
            localStorage.setItem('lastAnalysisData', JSON.stringify(data));

            // Navigate to dashboard with prediction data
            setTimeout(() => {
                navigate('/dashboard', { state: { analysisData: data } });
            }, 600);
        } catch (err) {
            setUploadStatus('error');
            setErrorMessage(err.message || 'Failed to connect to the analysis server.');
        }
    };

    const formatFileSize = (bytes) => {
        if (bytes < 1024) return `${bytes} B`;
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    };

    const stepperProgress = currentStep === 1 ? '12.5%' : currentStep === 2 ? '37.5%' : '62.5%';

    return (
        <div className="flex flex-col h-full">
            <div className="flex flex-col md:flex-row justify-between items-start md:items-end mb-8 gap-4">
                <div>
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Step 1: Upload Battery Data</h1>
                    <p className="text-text-secondary-light dark:text-text-secondary-dark mt-1 text-sm">Vehicle ID: <span className="text-primary font-mono font-bold tracking-wider">VIN-882-MX-23</span> • Standard Certification Protocol</p>
                </div>
            </div>

            <div className="bg-card-light dark:bg-card-dark p-8 rounded-xl border border-border-light dark:border-border-dark shadow-xl flex flex-col">
                <div className="flex justify-between items-center mb-8">
                    <h2 className="text-xl font-bold text-gray-900 dark:text-white">Guided Inspection Workflow</h2>
                    <div className="flex items-center gap-2 text-sm text-text-secondary-light dark:text-text-secondary-dark">
                        <span className="material-symbols-outlined text-base text-primary">play_circle</span>
                        <span>Task Progress: <span className="font-medium text-gray-900 dark:text-white">{currentStep} / 4</span></span>
                    </div>
                </div>

                {/* Progress Stepper */}
                <div className="flex items-center justify-between mb-12 relative px-4">
                    <div className="absolute top-1/2 left-0 right-0 h-0.5 bg-border-light dark:bg-border-dark -translate-y-1/2"></div>
                    <div className="absolute top-1/2 left-0 h-0.5 bg-primary -translate-y-1/2 transition-all duration-500" style={{ width: stepperProgress }}></div>

                    {[
                        { num: 1, label: 'CSV Upload' },
                        { num: 2, label: 'Health Checkup' },
                        { num: 3, label: 'Summary' },
                        { num: 4, label: 'Certificate' },
                    ].map((step) => (
                        <div key={step.num} className="flex items-center flex-col relative z-10 w-1/4">
                            <div className={`w-10 h-10 rounded-full border-2 flex items-center justify-center font-bold text-sm transition-all duration-300 ${step.num < currentStep
                                ? 'border-primary bg-primary text-black'
                                : step.num === currentStep
                                    ? 'border-primary bg-background-dark text-primary shadow-[0_0_15px_rgba(181,224,9,0.2)]'
                                    : 'border-transparent bg-border-light dark:bg-border-dark text-text-secondary-light dark:text-text-secondary-dark'
                                }`}>
                                {step.num < currentStep ? (
                                    <span className="material-symbols-outlined text-lg">check</span>
                                ) : step.num}
                            </div>
                            <span className={`text-xs mt-3 font-bold uppercase tracking-wider ${step.num <= currentStep
                                ? 'text-gray-900 dark:text-white'
                                : 'text-text-secondary-light dark:text-text-secondary-dark font-medium'
                                }`}>{step.label}</span>
                        </div>
                    ))}
                </div>

                {/* Upload Area */}
                <div
                    className={`flex-1 bg-background-light dark:bg-background-dark p-8 rounded-xl border-2 border-dashed flex flex-col items-center justify-center text-center group transition-all duration-300 min-h-[400px] ${isDragging
                        ? 'border-primary bg-primary/5'
                        : selectedFile
                            ? 'border-primary/50 bg-primary/5'
                            : 'border-border-light dark:border-border-dark hover:border-primary/50'
                        }`}
                    onDragOver={handleDragOver}
                    onDragLeave={handleDragLeave}
                    onDrop={handleDrop}
                >
                    {/* Uploading spinner */}
                    {uploadStatus === 'uploading' && (
                        <div className="flex flex-col items-center gap-6 animate-pulse">
                            <div className="w-20 h-20 rounded-full bg-primary/10 flex items-center justify-center">
                                <span className="material-symbols-outlined text-primary text-5xl animate-spin">progress_activity</span>
                            </div>
                            <h3 className="text-2xl font-bold text-gray-900 dark:text-white">Analyzing Battery Data…</h3>
                            <p className="text-text-secondary-light dark:text-text-secondary-dark text-lg">Running model predictions on {selectedFile?.name}</p>
                            <div className="w-64 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden mt-2">
                                <div className="h-full bg-primary rounded-full animate-[loading_2s_ease-in-out_infinite]" style={{ width: '60%' }}></div>
                            </div>
                        </div>
                    )}

                    {/* Success state */}
                    {uploadStatus === 'done' && (
                        <div className="flex flex-col items-center gap-6">
                            <div className="w-20 h-20 rounded-full bg-green-500/10 flex items-center justify-center">
                                <span className="material-symbols-outlined text-green-500 text-5xl">check_circle</span>
                            </div>
                            <h3 className="text-2xl font-bold text-gray-900 dark:text-white">Analysis Complete!</h3>
                            <p className="text-text-secondary-light dark:text-text-secondary-dark text-lg">Redirecting to dashboard…</p>
                        </div>
                    )}

                    {/* Default / file-selected state */}
                    {(uploadStatus === 'idle' || uploadStatus === 'error') && !selectedFile && (
                        <>
                            <div className="w-20 h-20 rounded-full bg-primary/10 flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
                                <span className="material-symbols-outlined text-primary text-5xl">upload_file</span>
                            </div>
                            <h3 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Diagnostic Data Entry</h3>
                            <p className="text-text-secondary-light dark:text-text-secondary-dark text-lg mb-8 max-w-md">
                                Upload the diagnostic log exported from the vehicle BMS. Supported format: <span className="text-primary font-mono">.CSV</span>
                            </p>
                            <input accept=".csv" className="hidden" id="file-upload" type="file" ref={fileInputRef} onChange={handleInputChange} />
                            <label className="cursor-pointer flex items-center gap-3 px-8 py-4 bg-primary text-black rounded-lg text-lg font-bold shadow-lg shadow-primary/20 hover:shadow-primary/40 transition-all hover:-translate-y-1 transform" htmlFor="file-upload">
                                <span className="material-symbols-outlined">folder_open</span>
                                Select CSV File
                            </label>
                            <p className="mt-4 text-sm text-text-secondary-light dark:text-text-secondary-dark">or drag and drop file here</p>
                        </>
                    )}

                    {/* File selected - show info */}
                    {(uploadStatus === 'idle' || uploadStatus === 'error') && selectedFile && (
                        <div className="flex flex-col items-center gap-4">
                            <div className="w-20 h-20 rounded-full bg-primary/10 flex items-center justify-center mb-2">
                                <span className="material-symbols-outlined text-primary text-5xl">description</span>
                            </div>
                            <h3 className="text-xl font-bold text-gray-900 dark:text-white">{selectedFile.name}</h3>
                            <p className="text-text-secondary-light dark:text-text-secondary-dark text-sm">
                                Size: <span className="font-mono text-primary">{formatFileSize(selectedFile.size)}</span>
                            </p>
                            <div className="flex gap-3 mt-4">
                                <button
                                    onClick={() => { setSelectedFile(null); setErrorMessage(''); if (fileInputRef.current) fileInputRef.current.value = ''; }}
                                    className="px-6 py-3 border border-border-light dark:border-border-dark text-text-secondary-light dark:text-text-secondary-dark rounded-lg text-sm font-medium hover:bg-white/5 transition-colors"
                                >
                                    Remove
                                </button>
                                <label className="cursor-pointer px-6 py-3 border border-primary/30 text-primary rounded-lg text-sm font-medium hover:bg-primary/5 transition-colors" htmlFor="file-upload">
                                    Change File
                                </label>
                            </div>
                            <input accept=".csv" className="hidden" id="file-upload" type="file" ref={fileInputRef} onChange={handleInputChange} />
                        </div>
                    )}

                    {/* Error message */}
                    {errorMessage && (
                        <div className="mt-6 flex items-center gap-2 text-red-500 bg-red-500/10 border border-red-500/20 px-4 py-3 rounded-lg max-w-lg">
                            <span className="material-symbols-outlined text-lg">error</span>
                            <p className="text-sm font-medium">{errorMessage}</p>
                        </div>
                    )}

                    {(uploadStatus === 'idle' || uploadStatus === 'error') && (
                        <div className="mt-12 w-full max-w-2xl grid grid-cols-1 md:grid-cols-3 gap-4">
                            <div className="flex items-center gap-3 p-4 bg-card-light dark:bg-card-dark rounded-lg border border-border-light dark:border-border-dark">
                                <span className="material-symbols-outlined text-primary">description</span>
                                <div className="text-left">
                                    <p className="text-xs font-bold text-gray-900 dark:text-white uppercase">Expected Format</p>
                                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark">BMS_LOG_V2.0</p>
                                </div>
                            </div>
                            <div className="flex items-center gap-3 p-4 bg-card-light dark:bg-card-dark rounded-lg border border-border-light dark:border-border-dark">
                                <span className="material-symbols-outlined text-primary">history</span>
                                <div className="text-left">
                                    <p className="text-xs font-bold text-gray-900 dark:text-white uppercase">Last Export</p>
                                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark">Within 24 Hours</p>
                                </div>
                            </div>
                            <div className="flex items-center gap-3 p-4 bg-card-light dark:bg-card-dark rounded-lg border border-border-light dark:border-border-dark">
                                <span className="material-symbols-outlined text-primary">memory</span>
                                <div className="text-left">
                                    <p className="text-xs font-bold text-gray-900 dark:text-white uppercase">Data Range</p>
                                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark">Full Discharge Cycle</p>
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                <div className="flex justify-between items-center mt-10 pt-6 border-t border-border-light dark:border-border-dark">
                    <div className="flex items-center gap-2 text-yellow-500">
                        <span className="material-symbols-outlined text-lg">info</span>
                        <span className="text-xs font-medium italic">Ensure the vehicle ignition is OFF during data export to CSV.</span>
                    </div>
                    <div className="flex gap-4">
                        <button className="flex items-center gap-2 px-6 py-3 border border-border-light dark:border-border-dark text-text-secondary-light dark:text-text-secondary-dark rounded-lg text-base font-medium hover:bg-white/5 transition-colors cursor-not-allowed" disabled>
                            <span className="material-symbols-outlined text-lg">arrow_back</span>
                            Previous
                        </button>
                        <button
                            onClick={handleAnalyze}
                            disabled={!selectedFile || uploadStatus === 'uploading' || uploadStatus === 'done'}
                            className={`flex items-center gap-2 px-8 py-3 rounded-lg text-base font-bold transition-all ${selectedFile && uploadStatus !== 'uploading' && uploadStatus !== 'done'
                                ? 'bg-primary text-black hover:shadow-lg hover:shadow-primary/30 hover:-translate-y-0.5 transform cursor-pointer'
                                : 'bg-gray-700 text-gray-400 cursor-not-allowed'
                                }`}
                        >
                            {uploadStatus === 'uploading' ? 'Analyzing…' : 'Analyze Data'}
                            <span className="material-symbols-outlined text-lg">arrow_forward</span>
                        </button>
                    </div>
                </div>
            </div>

            <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-card-light dark:bg-card-dark p-6 rounded-xl border border-border-light dark:border-border-dark">
                    <div className="flex items-center gap-3 mb-4">
                        <span className="material-symbols-outlined text-blue-500">help</span>
                        <h4 className="text-sm font-semibold">Common Issues</h4>
                    </div>
                    <ul className="space-y-2">
                        <li className="text-xs text-text-secondary-light dark:text-text-secondary-dark flex items-start gap-2">
                            <span className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1.5 flex-shrink-0"></span>
                            Log file corrupted during export? Retry export from BMS.
                        </li>
                        <li className="text-xs text-text-secondary-light dark:text-text-secondary-dark flex items-start gap-2">
                            <span className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1.5 flex-shrink-0"></span>
                            Incorrect file extension? Only .CSV is accepted.
                        </li>
                    </ul>
                </div>
                <div className="bg-card-light dark:bg-card-dark p-6 rounded-xl border border-border-light dark:border-border-dark">
                    <div className="flex items-center gap-3 mb-4">
                        <span className="material-symbols-outlined text-green-500">verified</span>
                        <h4 className="text-sm font-semibold">Security Note</h4>
                    </div>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark leading-relaxed">
                        All uploaded diagnostic logs are encrypted and hashed before processing to ensure data integrity and compliance with national privacy standards.
                    </p>
                </div>
                <div className="bg-card-light dark:bg-card-dark p-6 rounded-xl border border-border-light dark:border-border-dark">
                    <div className="flex items-center gap-3 mb-4">
                        <span className="material-symbols-outlined text-primary">support_agent</span>
                        <h4 className="text-sm font-semibold">Need Help?</h4>
                    </div>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark mb-3">Stuck on data export? Contact center support.</p>
                    <button className="w-full py-2 bg-background-light dark:bg-background-dark text-xs font-bold rounded-lg border border-border-light dark:border-border-dark hover:text-primary transition-colors">
                        VIEW GUIDEBOOK
                    </button>
                </div>
            </div>
        </div>
    );
};

export default Inspections;
