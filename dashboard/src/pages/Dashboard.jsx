import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { LineChart, Line, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

// ---------------------------------------------------------------------------
// Fallback mock data (shown when no analysis has been run yet)
// ---------------------------------------------------------------------------
const MOCK_DATA = {
    summary: {
        health_grade: 'A-', health_label: 'Excellent', health_pct: 92,
        risk_label: 'Low', risk_level: 1, risk_pct: 15,
        confidence: 98.4, data_points: 420,
        mean_ttf: 8.2, soh: 92,
    },
    column_stats: {
        voltage: { mean: 402.5, min: 395, max: 410, std: 0.012 },
        current: { mean: 0.0, min: -120, max: 160, std: 35 },
        temperature: { mean: 32, min: 22, max: 38, std: 3.2 },
    },
    charts: {
        temperature: Array.from({ length: 20 }, (_, i) => ({ time: i, value: 25 + Math.random() * 5 + (i > 10 ? 5 : 0) })),
        voltage: Array.from({ length: 20 }, (_, i) => ({ time: i, value: 3.8 + Math.random() * 0.05 })),
    },
    alerts: [
        { severity: 'error', title: 'Module 3 Anomaly', message: 'Slight impedance variance detected in cell block A.', icon: 'error' },
        { severity: 'warning', title: 'Fast Charging Freq.', message: 'User exceeds recommended DC fast charging ratio.', icon: 'warning' },
    ],
};

// ---------------------------------------------------------------------------
// Helper maps
// ---------------------------------------------------------------------------
const gradeColorMap = {
    'A': 'green', 'A-': 'green',
    'B+': 'blue', 'B': 'blue', 'B-': 'blue',
    'C': 'yellow', 'C-': 'yellow',
    'D': 'red', 'F': 'red',
};

const severityStyle = {
    error: { bg: 'bg-red-500/10', border: 'border-red-500/20', text: 'text-red-500', sub: 'text-red-400/80' },
    warning: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/20', text: 'text-yellow-500', sub: 'text-yellow-600/80 dark:text-yellow-500/80' },
    info: { bg: 'bg-green-500/10', border: 'border-green-500/20', text: 'text-green-500', sub: 'text-green-400/80' },
};

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------
const Dashboard = () => {
    const location = useLocation();
    const navigate = useNavigate();
    const [isGenerating, setIsGenerating] = useState(false);

    // Use real analysis data if available from navigation, otherwise check localStorage
    const navData = location.state?.analysisData || null;
    const savedData = !navData ? (() => {
        try { return JSON.parse(localStorage.getItem('lastAnalysisData')); } catch { return null; }
    })() : null;
    const analysisData = navData || savedData;
    const isLive = !!analysisData;
    const data = analysisData || MOCK_DATA;

    const { summary, column_stats, charts, alerts } = data;
    const gradeColor = gradeColorMap[summary.health_grade] || 'green';

    // SOH donut chart
    const sohValue = summary.soh ?? 92;
    const sohData = [
        { name: 'SOH', value: sohValue },
        { name: 'Loss', value: 100 - sohValue },
    ];

    // Chart data
    const tempLogData = charts?.temperature?.length ? charts.temperature : MOCK_DATA.charts.temperature;
    const voltageData = charts?.voltage?.length ? charts.voltage : MOCK_DATA.charts.voltage;

    // Stats
    const voltageStats = column_stats?.voltage || { mean: 402.5 };
    const currentStats = column_stats?.current || { mean: 0.0 };
    const tempStats = column_stats?.temperature || { mean: 32, max: 38 };

    // Thermal stability label
    const thermalLabel = tempStats.max > 45 ? 'Poor' : tempStats.max > 35 ? 'Fair' : 'Good';
    const thermalDesc = tempStats.max > 45
        ? `Peak temp ${tempStats.max}°C exceeds safe range.`
        : `Operating within ${Math.round(tempStats.mean - (tempStats.std || 3))}°C – ${tempStats.max}°C range consistently.`;

    // Voltage deviation
    const voltDev = voltageStats.std ?? 0.012;
    const voltDevLabel = voltDev > 0.05 ? 'High' : voltDev > 0.02 ? 'Moderate' : 'Minimal';

    // Additional stats for certificate generation
    const cyclesStats = column_stats?.charge_cycles || {};
    const impedanceStats = column_stats?.impedance || {};

    const handleApprove = async () => {
        setIsGenerating(true);
        try {
            const payload = {
                vehicleId: data.file_name || 'TES-882-MX-23',
                healthGrade: summary.health_grade,
                riskLevel: summary.risk_label,
                meanTtf: summary.mean_ttf,
                soh: summary.soh,
                confidence: summary.confidence,
                voltageMean: voltageStats.mean,
                voltageMax: voltageStats.max,
                voltageMin: voltageStats.min,
                voltageStd: voltageStats.std,
                currentMean: currentStats.mean,
                currentMax: currentStats.max,
                currentMin: currentStats.min,
                temperatureMean: tempStats.mean,
                temperatureMax: tempStats.max,
                temperatureMin: tempStats.min,
                // Charge cycles stats for odometer estimation
                cyclesMean: cyclesStats.mean || 0,
                cyclesMax: cyclesStats.max || 0,
                // Impedance stats
                impedanceMean: impedanceStats.mean || 0,
                impedanceMax: impedanceStats.max || 0,
                inspector: 'Admin',
                status: 'CERTIFIED'
            };

            const response = await fetch('/api/generate_certificate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(payload),
            });

            if (!response.ok) throw new Error('Failed to generate document');

            const blob = await response.blob();
            // Determine filename from content-disposition header if possible
            const contentDisposition = response.headers.get('content-disposition');
            let filename = `Report_Cert_${payload.vehicleId}.pdf`;
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
                if (filenameMatch && filenameMatch[1]) {
                    filename = filenameMatch[1].replace(/['"]/g, '');
                }
            }

            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            console.error('Error generating certificate:', error);
            alert('Could not generate the certificate. Please make sure the backend endpoint is running.');
        } finally {
            setIsGenerating(false);
        }
    };

    return (
        <div className="flex flex-col gap-6">
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                <div>
                    <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Battery Health Inspection</h1>
                    <p className="text-text-secondary-light dark:text-text-secondary-dark mt-1 text-sm">
                        {isLive ? (
                            <>Analysis of <span className="text-primary font-mono font-bold">{data.file_name}</span> • <span className="text-primary font-bold">{data.valid_rows}</span> data points</>
                        ) : (
                            <>Vehicle ID: <span className="text-primary font-bold">TES-882-MX-23</span> • Model S Plaid</>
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
                            New Analysis
                        </button>
                    )}
                    <button className="px-6 py-2 bg-white dark:bg-card-dark border border-gray-200 dark:border-gray-700 rounded-lg text-gray-900 dark:text-white text-sm font-semibold hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">
                        Export Report
                    </button>
                    <button 
                        onClick={handleApprove}
                        disabled={isGenerating}
                        className={`px-6 py-2 bg-primary text-black rounded-lg text-sm font-bold flex items-center gap-2 transition-colors shadow-[0_0_15px_rgba(181,224,9,0.3)] ${isGenerating ? 'opacity-70 cursor-not-allowed' : 'hover:bg-primary-dim'}`}
                    >
                        {isGenerating ? (
                            <span className="material-symbols-outlined text-lg animate-spin">progress_activity</span>
                        ) : (
                            <span className="material-symbols-outlined text-lg">check_circle</span>
                        )}
                        {isGenerating ? 'Generating...' : 'Approve Certification'}
                    </button>
                </div>
            </div>

            {/* Live data banner */}
            {isLive && (
                <div className="flex items-center gap-3 px-4 py-3 bg-primary/10 border border-primary/20 rounded-xl">
                    <span className="material-symbols-outlined text-primary">science</span>
                    <p className="text-sm text-gray-900 dark:text-white">
                        <span className="font-bold">Live Analysis</span> — Results generated from uploaded CSV ({data.total_rows} rows, {summary.data_points} valid).
                        Model: RandomForestRegressor. Features used: <span className="font-mono text-primary text-xs">{data.feature_columns?.join(', ')}</span>
                    </p>
                </div>
            )}

            {/* Top Metrics Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {/* Health Grade */}
                <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark relative overflow-hidden group">
                    <div className="absolute top-0 right-0 p-4 opacity-10">
                        <span className={`material-symbols-outlined text-6xl text-${gradeColor}-500`}>health_and_safety</span>
                    </div>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Health Grade</p>
                    <div className="flex items-end gap-2">
                        <span className="text-4xl font-bold text-gray-900 dark:text-white">{summary.health_grade}</span>
                        <span className={`text-sm font-bold text-${gradeColor}-500 mb-1`}>{summary.health_label}</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className={`h-full bg-${gradeColor}-500 rounded-full transition-all duration-700`} style={{ width: `${summary.health_pct}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2">
                        {summary.health_pct >= 80 ? 'Top 5% of fleet condition' : `Health score: ${summary.health_pct}%`}
                    </p>
                </div>

                {/* Risk Level */}
                <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark relative overflow-hidden">
                    <div className="absolute top-0 right-0 p-4 opacity-10">
                        <span className={`material-symbols-outlined text-6xl ${summary.risk_level <= 2 ? 'text-green-500' : 'text-red-500'}`}>shield</span>
                    </div>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Calculated Risk</p>
                    <div className="flex items-end gap-2">
                        <span className="text-4xl font-bold text-gray-900 dark:text-white">{summary.risk_label}</span>
                        <span className="text-xs text-text-secondary-light dark:text-text-secondary-dark mb-1 font-mono">Level {summary.risk_level}</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className={`h-full ${summary.risk_pct < 30 ? 'bg-green-500' : summary.risk_pct < 60 ? 'bg-yellow-500' : 'bg-red-500'} rounded-full transition-all duration-700`} style={{ width: `${summary.risk_pct}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2">
                        {summary.risk_level <= 1 ? 'No critical faults' : `Risk factor: ${summary.risk_pct}%`}
                    </p>
                </div>

                {/* Confidence Score */}
                <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark relative overflow-hidden">
                    <div className="absolute top-0 right-0 p-4 opacity-10">
                        <span className="material-symbols-outlined text-6xl text-blue-500">verified</span>
                    </div>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Confidence Score</p>
                    <span className="text-4xl font-bold text-gray-900 dark:text-white">{summary.confidence}%</span>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className="h-full bg-blue-500 rounded-full transition-all duration-700" style={{ width: `${summary.confidence}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2">Based on {summary.data_points} data points</p>
                </div>

                {/* Remaining Life */}
                <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark relative overflow-hidden">
                    <div className="absolute top-0 right-0 p-4 opacity-10">
                        <span className="material-symbols-outlined text-6xl text-purple-500">timelapse</span>
                    </div>
                    <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark font-semibold uppercase tracking-wider mb-2">Est. Remaining Life</p>
                    <div className="flex items-end gap-2">
                        <span className="text-4xl font-bold text-gray-900 dark:text-white">{summary.mean_ttf}</span>
                        <span className="text-sm text-text-secondary-light dark:text-text-secondary-dark mb-1">Years</span>
                    </div>
                    <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full mt-4">
                        <div className="h-full bg-purple-500 rounded-full transition-all duration-700" style={{ width: `${Math.min(100, summary.mean_ttf * 10)}%` }}></div>
                    </div>
                    <p className="text-[10px] text-text-secondary-light dark:text-text-secondary-dark mt-2">
                        {isLive ? `Range: ${summary.min_ttf} – ${summary.max_ttf} years` : 'Based on current usage'}
                    </p>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Main Left: Battery Stress Analysis */}
                <div className="lg:col-span-2 bg-card-light dark:bg-card-dark p-8 rounded-2xl border border-border-light dark:border-border-dark flex flex-col justify-between">
                    <div className="flex justify-between items-start mb-6">
                        <h3 className="text-lg font-bold text-gray-900 dark:text-white">Battery Stress Analysis</h3>
                        <button className="text-text-secondary-light dark:text-text-secondary-dark hover:text-gray-900 dark:hover:text-white">
                            <span className="material-symbols-outlined">more_vert</span>
                        </button>
                    </div>

                    <div className="flex flex-col md:flex-row items-center gap-12">
                        {/* Donut Chart */}
                        <div className="relative w-48 h-48 flex-shrink-0">
                            <ResponsiveContainer width="100%" height="100%">
                                <PieChart>
                                    <Pie
                                        data={sohData}
                                        cx="50%"
                                        cy="50%"
                                        innerRadius={60}
                                        outerRadius={80}
                                        fill="#8884d8"
                                        paddingAngle={5}
                                        dataKey="value"
                                        startAngle={90}
                                        endAngle={-270}
                                        stroke="none"
                                    >
                                        <Cell key="cell-0" fill="#b5e009" />
                                        <Cell key="cell-1" fill="#1f2937" />
                                    </Pie>
                                </PieChart>
                            </ResponsiveContainer>
                            <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 text-center">
                                <div className="text-3xl font-bold text-gray-900 dark:text-white">{sohValue}%</div>
                                <div className="text-[10px] uppercase text-text-secondary-light dark:text-text-secondary-dark font-bold tracking-wider">SOH</div>
                            </div>
                        </div>

                        {/* Analysis List */}
                        <div className="flex-1 space-y-6 w-full">
                            <div className="flex items-start gap-4">
                                <div className="w-2 h-2 rounded-full bg-primary mt-1.5"></div>
                                <div>
                                    <div className="flex justify-between w-full min-w-[200px]">
                                        <span className="text-sm text-text-secondary-light dark:text-text-secondary-dark">Thermal Stability</span>
                                        <span className="text-sm font-bold text-gray-900 dark:text-white">{thermalLabel}</span>
                                    </div>
                                    <p className="text-[11px] text-text-secondary-light dark:text-text-secondary-dark mt-1">{thermalDesc}</p>
                                </div>
                            </div>

                            <div className="flex items-start gap-4">
                                <div className="w-2 h-2 rounded-full bg-blue-500 mt-1.5"></div>
                                <div>
                                    <div className="flex justify-between w-full min-w-[200px]">
                                        <span className="text-sm text-text-secondary-light dark:text-text-secondary-dark">Predicted Lifespan</span>
                                        <span className="text-sm font-bold text-gray-900 dark:text-white">{summary.mean_ttf} Years</span>
                                    </div>
                                    <p className="text-[11px] text-text-secondary-light dark:text-text-secondary-dark mt-1">
                                        {isLive ? `Model prediction range: ${summary.min_ttf} – ${summary.max_ttf} years` : 'Within expected range for mileage.'}
                                    </p>
                                </div>
                            </div>

                            <div className="flex items-start gap-4">
                                <div className="w-2 h-2 rounded-full bg-purple-500 mt-1.5"></div>
                                <div>
                                    <div className="flex justify-between w-full min-w-[200px]">
                                        <span className="text-sm text-text-secondary-light dark:text-text-secondary-dark">Cell Voltage Deviation</span>
                                        <span className="text-sm font-bold text-gray-900 dark:text-white">{voltDevLabel} ({voltDev.toFixed(3)}V)</span>
                                    </div>
                                    <p className="text-[11px] text-text-secondary-light dark:text-text-secondary-dark mt-1">
                                        {voltDev < 0.02 ? 'Perfectly balanced cells across modules.' : 'Some voltage variation detected across cells.'}
                                    </p>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-4 mt-8">
                        <div className="bg-gray-100 dark:bg-background-dark/50 rounded-xl p-4 border border-border-light dark:border-border-dark">
                            <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider mb-1">Voltage</p>
                            <p className="text-2xl font-bold text-gray-900 dark:text-white">{voltageStats.mean} V</p>
                        </div>
                        <div className="bg-gray-100 dark:bg-background-dark/50 rounded-xl p-4 border border-border-light dark:border-border-dark">
                            <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider mb-1">Current</p>
                            <p className="text-2xl font-bold text-gray-900 dark:text-white">{currentStats.mean} A</p>
                        </div>
                    </div>
                </div>

                {/* Right Column: Widgets */}
                <div className="space-y-6">
                    {/* Temp Log */}
                    <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark">
                        <div className="flex justify-between items-center mb-4">
                            <div className="flex items-center gap-2">
                                <div className="w-6 h-6 rounded bg-green-500/10 flex items-center justify-center">
                                    <span className="material-symbols-outlined text-sm text-green-500">thermometer</span>
                                </div>
                                <span className="font-bold text-sm text-gray-900 dark:text-white">Temp. Log</span>
                            </div>
                            <span className={`text-xs font-bold ${tempStats.max > 40 ? 'text-red-500' : 'text-green-500'}`}>
                                {tempStats.max > 40 ? '⚠ High' : '+2%'}
                            </span>
                        </div>
                        <div className="h-16 w-full">
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={tempLogData}>
                                    <Line type="monotone" dataKey="value" stroke="#22C55E" strokeWidth={2} dot={false} />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                        <div className="flex justify-between mt-2 text-[10px] text-text-secondary-light dark:text-text-secondary-dark">
                            <span>Max: {tempStats.max}°C</span>
                            <span>Avg: {Math.round(tempStats.mean)}°C</span>
                        </div>
                    </div>

                    {/* Voltage Stability */}
                    <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark">
                        <div className="flex justify-between items-center mb-4">
                            <div className="flex items-center gap-2">
                                <div className="w-6 h-6 rounded bg-blue-500/10 flex items-center justify-center">
                                    <span className="material-symbols-outlined text-sm text-blue-500">bolt</span>
                                </div>
                                <span className="font-bold text-sm text-gray-900 dark:text-white">Voltage Stability</span>
                            </div>
                            <span className="text-xs font-medium text-text-secondary-light dark:text-text-secondary-dark">
                                {voltDev < 0.02 ? 'Steady' : 'Variable'}
                            </span>
                        </div>
                        <div className="h-16 w-full">
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={voltageData}>
                                    <Line type="monotone" dataKey="value" stroke="#3B82F6" strokeWidth={2} dot={false} />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                        <div className="flex justify-between mt-2 text-[10px] text-text-secondary-light dark:text-text-secondary-dark">
                            <span>Var: {(voltDev * 100).toFixed(1)}%</span>
                            <span>Avg: {voltageStats.mean} V</span>
                        </div>
                    </div>

                    {/* Diagnostic Alerts */}
                    <div className="bg-card-light dark:bg-card-dark p-5 rounded-2xl border border-border-light dark:border-border-dark flex-1">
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
