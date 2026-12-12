import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

// ---------------------------------------------------------------------------
// Fallback mock data (shown before file upload)
// ---------------------------------------------------------------------------
const MOCK_DATA = {
    file_name: '01_healthy_multicycle.csv',
    model_info: {
        model_1_soh: { name: 'HistGradientBoosting', target: 'soh_pct' },
        model_2_rul: { name: 'GradientBoosting', target: 'rul_cycles' },
        model_3_remaining_time: { name: 'HistGradientBoostingRegressor', target: 'remaining_time_s' },
    },
    summary: {
        soh_pct: 97.8,
        soh_available: true,
        health_grade: 'A',
        health_label: 'Grade A — EXCELLENT HEALTH (SOH >= 90%)',
        rul_cycles: 321,
        remaining_time_min: 31.1,
        remaining_time_hours: 0.52,
        prediction_reliability: 'HIGH',
        discharge_status: 'DISCHARGING',
        discharge_status_label: 'Active Discharge Cycle (> 3.00V)',
        risk_label: 'Low Operational Risk',
        risk_level: 1,
        risk_pct: 15,
        confidence: 95.0,
        soh_disclaimer: 'SOH estimated via Model 1.',
        rul_disclaimer: 'RUL estimated via Model 2 in cycles until EOL (SOH <= 80.0%).',
    },
    column_stats: {
        voltage: { mean: 3.68, min: 3.00, max: 4.15, std: 0.25 },
        current: { mean: 2.00, min: 0.50, max: 2.50, std: 0.40 },
        temperature: { mean: 27.5, min: 22.0, max: 32.0, std: 2.5 },
    },
    alerts: [
        { severity: 'info', title: 'System Operating Normally', message: 'All telemetry parameters within optimal range.', icon: 'check_circle' },
    ],
};

const gradeColorMap = {
    'A': { bg: 'bg-green-500/10', text: 'text-green-500', border: 'border-green-500/30' },
    'B': { bg: 'bg-blue-500/10', text: 'text-blue-500', border: 'border-blue-500/30' },
    'C': { bg: 'bg-yellow-500/10', text: 'text-yellow-500', border: 'border-yellow-500/30' },
    'D': { bg: 'bg-orange-500/10', text: 'text-orange-500', border: 'border-orange-500/30' },
    'F': { bg: 'bg-red-500/10', text: 'text-red-500', border: 'border-red-500/30' },
    'N/A': { bg: 'bg-gray-500/10', text: 'text-gray-400', border: 'border-gray-500/30' },
};

const severityStyle = {
    error: { bg: 'bg-red-500/10', border: 'border-red-500/20', text: 'text-red-500', sub: 'text-red-400/80' },
    warning: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/20', text: 'text-yellow-500', sub: 'text-yellow-600/80 dark:text-yellow-500/80' },
    info: { bg: 'bg-green-500/10', border: 'border-green-500/20', text: 'text-green-500', sub: 'text-green-400/80' },
};

const Dashboard = () => {
    const location = useLocation();
    const navigate = useNavigate();
    const [isGenerating, setIsGenerating] = useState(false);

    const navData = location.state?.analysisData || null;
    const savedData = !navData ? (() => {
        try { return JSON.parse(localStorage.getItem('lastAnalysisData')); } catch { return null; }
    })() : null;

    const analysisData = navData || savedData;
    const isLive = !!analysisData;
    const data = analysisData || MOCK_DATA;

    const { summary, column_stats, alerts } = data;
    const sohAvailable = summary.soh_available ?? true;
    const gradeStyle = gradeColorMap[summary.health_grade] || gradeColorMap['N/A'];

    const sohValue = summary.soh_pct;
    const sohDisplay = sohValue !== null && sohValue !== undefined ? `${sohValue}%` : 'N/A';
    const rulDisplay = summary.rul_cycles !== null && summary.rul_cycles !== undefined ? `${summary.rul_cycles} cycles` : 'N/A';
    const remMin = summary.remaining_time_min ?? 0.0;
    const reliability = summary.prediction_reliability || 'HIGH';

    const voltageStats = column_stats?.voltage || { mean: 3.65, max: 4.10, min: 3.00 };
    const currentStats = column_stats?.current || { mean: 2.00 };
    const tempStats = column_stats?.temperature || { mean: 28.5, max: 35.0 };

    const handleApprove = async () => {
        setIsGenerating(true);
        try {
            const payload = {
                vehicleId: data.file_name || 'EV-PACK-01',
                soh_pct: sohValue,
                health_grade: summary.health_grade,
                rul_cycles: summary.rul_cycles,
                remaining_time_min: remMin,
                prediction_reliability: reliability,
                risk_label: summary.risk_label,
                voltage: voltageStats.mean,
                temperature: tempStats.mean,
            };

            const response = await fetch('/api/generate_certificate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });

            if (!response.ok) throw new Error('Failed to generate document');

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `Battery_Health_Certificate_${payload.vehicleId}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            console.error('Error generating certificate:', error);
            alert('Could not generate certificate. Ensure backend API is active.');
        } finally {
            setIsGenerating(false);
        }
    };

    return (
        <div className="flex flex-col gap-6">
            {/* Header Title & Actions */}
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                <div>
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">EV Battery Health & Intelligence System</h1>
                    <p className="text-text-secondary-light dark:text-text-secondary-dark mt-1 text-sm">
                        {isLive ? (
                            <>Analysis of <span className="text-primary font-mono font-bold">{data.file_name}</span> • <span className="text-primary font-bold">{data.n_samples_predicted || 0}</span> rows processed</>
                        ) : (
                            <>Multi-Model Intelligence Overview • <span className="text-primary font-bold">EV-BHIS Pipeline</span></>
                        )}
                    </p>
                </div>
                <div className="flex gap-4">
                    {isLive && (
                        <button
                            onClick={() => navigate('/inspections')}
                            className="px-6 py-2 bg-white dark:bg-card-dark border border-gray-200 dark:border-gray-700 rounded-lg text-gray-900 dark:text-white text-sm font-semibold hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors flex items-center gap-2"
                        >
                            <span className="material-symbols-outlined text-lg">arrow_back</span>
                            New Upload
                        </button>
                    )}
                    <button 
                        onClick={handleApprove}
                        disabled={isGenerating}
                        className={`px-6 py-2 bg-primary text-black rounded-lg text-sm font-bold flex items-center gap-2 transition-colors shadow-[0_0_15px_rgba(181,224,9,0.3)] ${isGenerating ? 'opacity-70 cursor-not-allowed' : 'hover:bg-primary-dim'}`}
                    >
                        {isGenerating ? (
                            <span className="material-symbols-outlined text-lg animate-spin">progress_activity</span>
                        ) : (
                            <span className="material-symbols-outlined text-lg">workspace_premium</span>
                        )}
                        {isGenerating ? 'Generating...' : 'Generate Inspection Certificate'}
                    </button>
                </div>
            </div>

            {/* A. CLEAR DATA MODE INDICATOR BANNER */}
            <div className={`flex flex-col md:flex-row md:items-center justify-between px-5 py-3.5 rounded-xl border ${
                sohAvailable 
                    ? 'bg-primary/10 border-primary/30 text-gray-900 dark:text-white' 
                    : 'bg-cyan-500/10 border-cyan-500/30 text-gray-900 dark:text-white'
            }`}>
                <div className="flex items-center gap-3">
                    <span className={`material-symbols-outlined text-xl ${sohAvailable ? 'text-primary' : 'text-cyan-400'}`}>
                        {sohAvailable ? 'dataset' : 'electric_car'}
                    </span>
                    <div>
                        <p className={`text-xs font-extrabold uppercase tracking-wider ${sohAvailable ? 'text-primary' : 'text-cyan-400'}`}>
                            {sohAvailable ? 'ANALYSIS MODE: MULTI-CYCLE INTELLIGENCE' : 'ANALYSIS MODE: SINGLE-DISCHARGE TELEMETRY'}
                        </p>
                        <p className="text-xs text-gray-600 dark:text-gray-300 mt-0.5">
                            {sohAvailable 
                                ? 'Multi-cycle degradation telemetry active. SOH %, Health Grade, RUL cycles, and Remaining Discharge Time are all calculated via ML Models 1, 2, and 3.'
                                : 'Current discharge data supports operational analysis and remaining discharge-time estimation (Model 3). Multi-cycle history is required for SOH and RUL.'
                            }
                        </p>
                    </div>
                </div>
            </div>

            {/* D. SINGLE DISCHARGE INFORMATION BANNER (Clean, Non-Alarmist) */}
            {!sohAvailable && (
                <div className="p-4 bg-blue-500/10 border border-blue-500/25 rounded-xl flex items-start gap-3">
                    <span className="material-symbols-outlined text-blue-400 mt-0.5">info</span>
                    <div>
                        <p className="text-xs font-bold text-blue-400">Single-Discharge Telemetry Detected</p>
                        <p className="text-xs text-blue-300/90 mt-0.5 leading-relaxed">
                            SOH and RUL require multi-cycle battery history. They are intentionally shown as N/A rather than estimated from insufficient data. Estimated remaining discharge time remains active for the current discharge.
                        </p>
                    </div>
                </div>
            )}

            {/* PRIMARY INTELLIGENCE OUTPUT CARDS (5 Core Results) */}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-4">
                {/* 1. SOH % */}
                <div className={`p-5 rounded-2xl border relative overflow-hidden transition-all ${
                    sohAvailable 
                        ? 'bg-card-light dark:bg-card-dark border-border-light dark:border-border-dark' 
                        : 'bg-card-light dark:bg-card-dark border-gray-700/50 opacity-90'
                }`}>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">State of Health (SOH)</p>
                    <div className="flex items-end gap-2">
                        <span className={`text-3xl font-bold leading-tight ${sohAvailable ? 'text-gray-900 dark:text-white' : 'text-gray-400'}`}>{sohDisplay}</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className={`h-full ${sohAvailable ? 'bg-blue-500' : 'bg-gray-500/30'} rounded-full transition-all duration-700`} style={{ width: `${sohValue || 0}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2 font-medium">
                        {sohAvailable ? 'Model 1 • Baseline Q_ref = 2.50Ah' : 'Requires multi-cycle degradation history'}
                    </p>
                </div>

                {/* 2. Health Grade */}
                <div className={`p-5 rounded-2xl border relative overflow-hidden ${gradeStyle.bg} ${gradeStyle.border}`}>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Health Grade</p>
                    <div className="flex items-end gap-2">
                        <span className={`text-4xl font-extrabold ${gradeStyle.text}`}>{summary.health_grade}</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className={`h-full ${gradeStyle.text} bg-current rounded-full`} style={{ width: '100%' }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2 font-medium">
                        {sohAvailable ? 'Mapped strictly from SOH %' : 'Derived from SOH only'}
                    </p>
                </div>

                {/* 3. Remaining Useful Life (RUL) */}
                <div className={`p-5 rounded-2xl border relative overflow-hidden transition-all ${
                    sohAvailable 
                        ? 'bg-card-light dark:bg-card-dark border-border-light dark:border-border-dark' 
                        : 'bg-card-light dark:bg-card-dark border-gray-700/50 opacity-90'
                }`}>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Remaining Useful Life</p>
                    <div className="flex items-end gap-2">
                        <span className={`text-3xl font-bold leading-tight ${sohAvailable ? 'text-gray-900 dark:text-white' : 'text-gray-400'}`}>{rulDisplay}</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className={`h-full ${sohAvailable ? 'bg-indigo-500' : 'bg-gray-500/30'} rounded-full transition-all duration-700`} style={{ width: `${Math.min(100, (summary.rul_cycles || 0) / 4.0)}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2 font-medium">
                        {sohAvailable ? 'Model 2 • EOL Threshold SOH \u2264 80%' : 'Requires cycle-history degradation data'}
                    </p>
                </div>

                {/* 4. Estimated Remaining Discharge Time (C. VISUALLY EMPHASIZED FOR SINGLE DISCHARGE) */}
                <div className={`p-5 rounded-2xl border relative overflow-hidden transition-all ${
                    !sohAvailable 
                        ? 'bg-purple-950/20 border-purple-500/50 shadow-[0_0_20px_rgba(168,85,247,0.15)]' 
                        : 'bg-card-light dark:bg-card-dark border-border-light dark:border-border-dark'
                }`}>
                    <div className="flex items-center justify-between mb-2">
                        <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider">Est. Remaining Time</p>
                        {!sohAvailable && (
                            <span className="px-1.5 py-0.5 bg-purple-500/20 text-purple-300 text-[9px] font-bold rounded uppercase">Active Model 3</span>
                        )}
                    </div>
                    <div className="flex items-end gap-2">
                        <span className="text-3xl font-bold text-purple-400 dark:text-purple-300">{remMin}</span>
                        <span className="text-xs text-text-secondary-light dark:text-text-secondary-dark mb-1 font-semibold">min</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className="h-full bg-purple-500 rounded-full transition-all duration-700" style={{ width: `${Math.min(100, remMin)}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2 font-medium">
                        Model 3 • Current discharge • Cutoff &le; 3.00 V
                    </p>
                </div>

                {/* 5. Prediction Reliability */}
                <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark relative overflow-hidden">
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Reliability</p>
                    <div className="flex items-end gap-2">
                        <span className={`text-2xl font-bold ${reliability === 'HIGH' ? 'text-green-500' : reliability === 'MEDIUM' ? 'text-yellow-500' : 'text-red-500'}`}>{reliability}</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className={`h-full ${reliability === 'HIGH' ? 'bg-green-500' : reliability === 'MEDIUM' ? 'bg-yellow-500' : 'bg-red-500'} rounded-full`} style={{ width: `${summary.confidence || 85}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2 font-medium">Deterministic Bounds Check</p>
                </div>
            </div>

            {/* F. SMALL "WHAT THIS MEANS" SECTION FOR SINGLE-DISCHARGE MODE */}
            {!sohAvailable && (
                <div className="p-5 bg-card-light dark:bg-card-dark rounded-2xl border border-border-light dark:border-border-dark">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-gray-400 mb-3 flex items-center gap-2">
                        <span className="material-symbols-outlined text-sm text-cyan-400">help_outline</span>
                        Understanding Telemetry Outputs in Single-Discharge Mode
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div className="p-3 bg-gray-50 dark:bg-background-dark/50 rounded-xl border border-border-light dark:border-border-dark">
                            <div className="flex items-center justify-between mb-1">
                                <span className="text-xs font-bold text-gray-300">State of Health (SOH)</span>
                                <span className="px-2 py-0.5 bg-gray-700 text-gray-400 text-[10px] rounded font-medium">Requires Multiple Cycles</span>
                            </div>
                            <p className="text-[11px] text-gray-400">Long-term battery capacity retention. Cannot be accurately estimated from a single trip without baseline history.</p>
                        </div>
                        <div className="p-3 bg-gray-50 dark:bg-background-dark/50 rounded-xl border border-border-light dark:border-border-dark">
                            <div className="flex items-center justify-between mb-1">
                                <span className="text-xs font-bold text-gray-300">Remaining Useful Life (RUL)</span>
                                <span className="px-2 py-0.5 bg-gray-700 text-gray-400 text-[10px] rounded font-medium">Requires Degradation History</span>
                            </div>
                            <p className="text-[11px] text-gray-400">Expected remaining cycles until 80% EOL boundary. Requires multi-cycle degradation trends.</p>
                        </div>
                        <div className="p-3 bg-purple-950/30 rounded-xl border border-purple-500/30">
                            <div className="flex items-center justify-between mb-1">
                                <span className="text-xs font-bold text-purple-300">Remaining Discharge Time</span>
                                <span className="px-2 py-0.5 bg-purple-500/20 text-purple-300 text-[10px] rounded font-medium">Available (Model 3 Active)</span>
                            </div>
                            <p className="text-[11px] text-gray-300">Time left in the current discharge trip down to 3.00V. Calculated dynamically from current telemetry.</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Secondary Operational Status & Detailed Analysis */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 bg-card-light dark:bg-card-dark p-6 rounded-2xl border border-border-light dark:border-border-dark flex flex-col justify-between">
                    <div>
                        <h3 className="text-base font-bold text-gray-900 dark:text-white mb-4">Operational Condition & Telemetry Summary</h3>

                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                            <div className="bg-gray-50 dark:bg-background-dark/50 p-4 rounded-xl border border-border-light dark:border-border-dark">
                                <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase font-semibold">Discharge Operating Status</p>
                                <p className="text-sm font-bold text-gray-900 dark:text-white mt-1">{summary.discharge_status_label || 'Discharging'}</p>
                            </div>
                            <div className="bg-gray-50 dark:bg-background-dark/50 p-4 rounded-xl border border-border-light dark:border-border-dark">
                                <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase font-semibold">Operational Risk</p>
                                <p className="text-sm font-bold text-gray-900 dark:text-white mt-1">{summary.risk_label}</p>
                            </div>
                            <div className="bg-gray-50 dark:bg-background-dark/50 p-4 rounded-xl border border-border-light dark:border-border-dark">
                                <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase font-semibold">Health Grade Mapping</p>
                                <p className="text-sm font-bold text-gray-900 dark:text-white mt-1">{summary.health_label}</p>
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-4">
                            <div className="bg-gray-100 dark:bg-background-dark/50 rounded-xl p-4 border border-border-light dark:border-border-dark">
                                <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider mb-1">Mean Voltage</p>
                                <p className="text-xl font-bold text-gray-900 dark:text-white">{voltageStats.mean} V</p>
                            </div>
                            <div className="bg-gray-100 dark:bg-background-dark/50 rounded-xl p-4 border border-border-light dark:border-border-dark">
                                <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider mb-1">Mean Current</p>
                                <p className="text-xl font-bold text-gray-900 dark:text-white">{currentStats.mean} A</p>
                            </div>
                            <div className="bg-gray-100 dark:bg-background-dark/50 rounded-xl p-4 border border-border-light dark:border-border-dark">
                                <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider mb-1">Max Temperature</p>
                                <p className="text-xl font-bold text-gray-900 dark:text-white">{tempStats.max} °C</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Diagnostic Alerts Column */}
                <div className="space-y-6">
                    <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark">
                        <h4 className="font-bold text-sm text-gray-900 dark:text-white mb-4">Diagnostic Alerts</h4>
                        <div className="space-y-3">
                            {alerts.map((alert, idx) => {
                                const style = severityStyle[alert.severity] || severityStyle.info;
                                return (
                                    <div key={idx} className={`${style.bg} border ${style.border} p-3 rounded-xl flex gap-3`}>
                                        <span className={`material-symbols-outlined ${style.text} text-sm mt-0.5`}>{alert.icon}</span>
                                        <div>
                                            <p className={`text-xs font-bold ${style.text}`}>{alert.title}</p>
                                            <p className={`text-[10px] ${style.sub} mt-0.5 leading-tight`}>{alert.message}</p>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
