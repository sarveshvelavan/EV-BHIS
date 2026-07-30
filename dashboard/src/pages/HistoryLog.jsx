import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';

// Grade badge styling map
const gradeBadgeClass = {
    'A': 'grade-badge-a', 'A-': 'grade-badge-a',
    'B': 'grade-badge-b', 'B-': 'grade-badge-b',
    'C': 'grade-badge-c', 'C-': 'grade-badge-c',
    'D': 'grade-badge-d', 'F': 'grade-badge-d',
};

const formatDate = (isoStr) => {
    const d = new Date(isoStr);
    return {
        date: d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
        time: d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
    };
};

const HistoryLog = () => {
    const navigate = useNavigate();
    const [searchQuery, setSearchQuery] = useState('');
    const [gradeFilter, setGradeFilter] = useState(null);
    const [statusFilter, setStatusFilter] = useState('All Statuses');

    // Load history from localStorage
    const history = useMemo(() => {
        try {
            return JSON.parse(localStorage.getItem('inspectionHistory') || '[]');
        } catch {
            return [];
        }
    }, []);

    // Apply filters
    const filteredHistory = useMemo(() => {
        return history.filter((item) => {
            if (searchQuery && !item.vehicleId.toLowerCase().includes(searchQuery.toLowerCase()) &&
                !item.fileName.toLowerCase().includes(searchQuery.toLowerCase())) {
                return false;
            }
            if (gradeFilter && item.healthGrade !== gradeFilter && !item.healthGrade.startsWith(gradeFilter)) {
                return false;
            }
            if (statusFilter !== 'All Statuses' && item.status !== statusFilter.toUpperCase()) {
                return false;
            }
            return true;
        });
    }, [history, searchQuery, gradeFilter, statusFilter]);

    const handleClearFilters = () => {
        setSearchQuery('');
        setGradeFilter(null);
        setStatusFilter('All Statuses');
    };

    const handleDeleteRecord = (id) => {
        const updated = history.filter(r => r.id !== id);
        localStorage.setItem('inspectionHistory', JSON.stringify(updated));
        window.location.reload();
    };

    return (
        <div className="flex h-full gap-6">
            <div className="flex-1 flex flex-col h-full overflow-hidden">
                <div className="mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div>
                        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inspection History Log</h1>
                        <p className="text-text-secondary-light dark:text-text-secondary-dark mt-1 text-sm">Review and manage past battery certification records.</p>
                    </div>
                    <div className="flex items-center gap-3">
                        <div className="relative">
                            <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary-dark text-xl">search</span>
                            <input
                                className="bg-card-light dark:bg-card-dark border border-border-light dark:border-border-dark text-gray-900 dark:text-white text-sm rounded-lg pl-10 pr-4 py-2 w-64 focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
                                placeholder="Search Vehicle ID..."
                                type="text"
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                            />
                        </div>
                        <button className="bg-card-light dark:bg-card-dark border border-border-light dark:border-border-dark px-4 py-2 rounded-lg text-sm flex items-center gap-2 hover:bg-white/5 transition-colors">
                            <span className="material-symbols-outlined text-lg">download</span>
                            Export
                        </button>
                    </div>
                </div>

                <div className="bg-card-light dark:bg-card-dark rounded-xl border border-border-light dark:border-border-dark overflow-hidden flex-1 flex flex-col">
                    <div className="overflow-auto custom-scrollbar flex-1">
                        <table className="w-full text-left border-collapse table-fixed">
                            <thead>
                                <tr className="bg-background-light dark:bg-background-dark/50 text-xs font-semibold text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider sticky top-0 backdrop-blur-sm z-10">
                                    <th className="px-6 py-4 border-b border-border-light dark:border-border-dark w-[14%]">Date</th>
                                    <th className="px-6 py-4 border-b border-border-light dark:border-border-dark w-[32%]">File / Vehicle</th>
                                    <th className="px-6 py-4 border-b border-border-light dark:border-border-dark w-[14%]">Battery Grade</th>
                                    <th className="px-6 py-4 border-b border-border-light dark:border-border-dark w-[16%]">Risk / TTF</th>
                                    <th className="px-6 py-4 border-b border-border-light dark:border-border-dark w-[14%]">Status</th>
                                    <th className="px-6 py-4 border-b border-light dark:border-border-dark text-right w-[10%]">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-border-light dark:divide-border-dark">
                                {filteredHistory.length === 0 ? (
                                    <tr>
                                        <td colSpan="6" className="px-6 py-16 text-center">
                                            <div className="flex flex-col items-center gap-3">
                                                <span className="material-symbols-outlined text-4xl text-text-secondary-dark/50">history</span>
                                                <p className="text-sm text-text-secondary-dark">
                                                    {history.length === 0
                                                        ? 'No inspections yet. Upload a CSV file in New Inspection to get started.'
                                                        : 'No results match your filters.'}
                                                </p>
                                                {history.length === 0 && (
                                                    <button
                                                        onClick={() => navigate('/inspections')}
                                                        className="mt-2 px-4 py-2 bg-primary text-black rounded-lg text-sm font-bold hover:shadow-lg transition-all"
                                                    >
                                                        New Inspection
                                                    </button>
                                                )}
                                            </div>
                                        </td>
                                    </tr>
                                ) : (
                                    filteredHistory.map((record) => {
                                        const { date, time } = formatDate(record.date);
                                        const badgeClass = gradeBadgeClass[record.healthGrade] || 'grade-badge-d';
                                        const isCertified = record.status === 'CERTIFIED';

                                        return (
                                            <tr key={record.id} className="group hover:bg-gray-50 dark:hover:bg-white/5 transition-colors">
                                                <td className="px-6 py-4 whitespace-nowrap">
                                                    <div className="text-sm font-medium text-gray-900 dark:text-white">{date}</div>
                                                    <div className="text-xs text-text-secondary-dark">{time}</div>
                                                </td>
                                                <td className="px-6 py-4">
                                                    <div className="font-mono text-sm text-primary truncate" title={record.fileName}>{record.fileName}</div>
                                                    <div className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{record.dataPoints?.toLocaleString()} data points • {record.totalRows?.toLocaleString()} rows</div>
                                                </td>
                                                <td className="px-6 py-4 whitespace-nowrap">
                                                    <span className={`inline-block px-3 py-1 rounded-full text-xs font-bold ${badgeClass}`}>
                                                        GRADE {record.healthGrade}
                                                    </span>
                                                </td>
                                                <td className="px-6 py-4 whitespace-nowrap">
                                                    <div className="text-sm font-medium text-gray-900 dark:text-white">{record.riskLabel} Risk</div>
                                                    <div className="text-xs text-text-secondary-dark mt-0.5">{record.meanTtf} yrs remaining</div>
                                                </td>
                                                <td className="px-6 py-4 whitespace-nowrap">
                                                    <span className={`inline-flex items-center gap-1.5 text-xs font-bold ${isCertified ? 'text-primary' : 'text-red-500'}`}>
                                                        <span className="material-symbols-outlined text-base">
                                                            {isCertified ? 'verified' : 'cancel'}
                                                        </span>
                                                        {record.status}
                                                    </span>
                                                </td>
                                                <td className="px-6 py-4 text-right">
                                                    <div className="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                                        <button
                                                            onClick={() => handleDeleteRecord(record.id)}
                                                            className="text-text-secondary-dark hover:text-red-500 transition-colors p-1"
                                                            title="Delete record"
                                                        >
                                                            <span className="material-symbols-outlined text-lg">delete</span>
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        );
                                    })
                                )}
                            </tbody>
                        </table>
                    </div>
                    <div className="px-6 py-4 bg-background-light dark:bg-background-dark/30 border-t border-border-light dark:border-border-dark flex items-center justify-between">
                        <span className="text-xs text-text-secondary-dark">
                            Showing {filteredHistory.length} of {history.length} inspections
                        </span>
                    </div>
                </div>
            </div>

            <aside className="w-72 flex-shrink-0 border-l border-border-light dark:border-border-dark bg-card-light dark:bg-card-dark flex flex-col rounded-xl overflow-hidden h-fit">
                <div className="p-6 border-b border-border-light dark:border-border-dark">
                    <div className="flex items-center justify-between mb-6">
                        <h3 className="font-semibold text-lg text-gray-900 dark:text-white">Filters</h3>
                        <button onClick={handleClearFilters} className="text-xs text-primary font-medium hover:underline">Clear all</button>
                    </div>
                    <div className="space-y-6">
                        <div>
                            <label className="block text-xs font-semibold text-text-secondary-dark uppercase tracking-wider mb-3">Battery Grade</label>
                            <div className="grid grid-cols-2 gap-2">
                                {['A', 'B', 'C', 'D'].map((grade) => (
                                    <button
                                        key={grade}
                                        onClick={() => setGradeFilter(gradeFilter === grade ? null : grade)}
                                        className={`px-3 py-2 text-xs font-medium border rounded-lg transition-colors ${gradeFilter === grade
                                            ? 'border-primary text-primary bg-primary/10'
                                            : 'border-border-light dark:border-border-dark hover:border-primary'
                                            }`}
                                    >
                                        Grade {grade}
                                    </button>
                                ))}
                            </div>
                        </div>
                        <div>
                            <label className="block text-xs font-semibold text-text-secondary-dark uppercase tracking-wider mb-3">Status</label>
                            <select
                                value={statusFilter}
                                onChange={(e) => setStatusFilter(e.target.value)}
                                className="w-full bg-background-light dark:bg-background-dark border border-border-light dark:border-border-dark text-gray-900 dark:text-white text-xs rounded-lg p-2 focus:outline-none focus:ring-1 focus:ring-primary"
                            >
                                <option>All Statuses</option>
                                <option>Certified</option>
                                <option>Rejected</option>
                            </select>
                        </div>
                    </div>
                </div>
                <div className="p-6 mt-auto">
                    <div className="bg-primary/10 border border-primary/20 rounded-xl p-4">
                        <div className="flex items-center gap-2 mb-2">
                            <span className="material-symbols-outlined text-primary text-sm">info</span>
                            <span className="text-xs font-bold text-gray-900 dark:text-white">Data Retention</span>
                        </div>
                        <p className="text-[11px] text-text-secondary-dark leading-relaxed">Records are retained for 5 years as per National EV Safety Regulation 4.02-B.</p>
                    </div>
                </div>
            </aside>
        </div>
    );
};

export default HistoryLog;
