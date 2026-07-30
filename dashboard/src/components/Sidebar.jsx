import React from 'react';
import { NavLink } from 'react-router-dom';

const Sidebar = () => {
    const navLinkClass = ({ isActive }) =>
        `flex items-center gap-3 px-3 py-2 rounded-lg group transition-all \${
            isActive 
            ? 'bg-primary text-black' 
            : 'text-text-secondary-light dark:text-text-secondary-dark hover:bg-gray-100 dark:hover:bg-white/5 hover:text-gray-900 dark:hover:text-white'
        }`;

    return (
        <aside className="w-64 flex-shrink-0 flex flex-col border-r border-border-light dark:border-border-dark bg-card-light dark:bg-card-dark transition-colors duration-200">
            <div className="h-16 flex items-center px-6 border-b border-border-light dark:border-border-dark">
                <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-primary text-3xl">bolt</span>
                    <span className="font-bold text-lg tracking-tight uppercase">E-Certify <span className="text-primary">Gov</span></span>
                </div>
            </div>
            <div className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
                <div className="flex items-center gap-3 px-3 py-3 mb-6 bg-background-light dark:bg-background-dark rounded-xl">
                    <img
                        alt="Officer Avatar"
                        className="w-10 h-10 rounded-full object-cover border-2 border-primary"
                        src="https://lh3.googleusercontent.com/aida-public/AB6AXuAOPxi7NEfeCX9JRqw-P5e0uwERs-CnH4_1nAUIe0l8LjBe0yBhGECvT9M_2oO6SnjbuL8LTfIgVe4n1B3SPjreZkEosAK8hXTBHt5uBlyAei5QguA7fVd5x0F_vfePlEXaUvwM8zvIaDZL-YsRJwl5O31sOnAA7s1kEVJL01QF58V1c3qjQyMdwsTVsnEdr0m0lg7kla6fWaMVUf6IU0_IHUmFE4QwzkUzN8MJoHVguSIBf3QmBZQjUrN9gcOO15dr9Ek4f3C4UMU"
                    />
                    <div className="overflow-hidden">
                        <p className="text-sm font-semibold truncate">Admin</p>
                        <p className="text-xs text-text-secondary-light dark:text-text-secondary-dark truncate">ID: 884-21-TX</p>
                    </div>
                </div>

                <div className="text-xs font-semibold text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider px-3 mb-2 mt-4">Main Menu</div>

                <NavLink to="/dashboard" className={navLinkClass}>
                    <span className="material-symbols-outlined">dashboard</span>
                    <span className="font-medium text-sm">Dashboard</span>
                </NavLink>

                <div className="text-xs font-semibold text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider px-3 mb-2 mt-4">Operations</div>

                <NavLink to="/inspections" className={navLinkClass}>
                    <span className="material-symbols-outlined">assignment</span>
                    <span className="font-medium text-sm">New Inspection</span>
                </NavLink>

                <NavLink to="/history" className={navLinkClass}>
                    <span className="material-symbols-outlined">history</span>
                    <span className="font-medium text-sm">History Log</span>
                </NavLink>

                <div className="text-xs font-semibold text-text-secondary-light dark:text-text-secondary-dark uppercase tracking-wider px-3 mb-2 mt-6">Administrative</div>

                <NavLink to="/settings" className={navLinkClass}>
                    <span className="material-symbols-outlined">settings</span>
                    <span className="font-medium text-sm">Center Settings</span>
                </NavLink>

                <NavLink to="/compliance" className={navLinkClass}>
                    <span className="material-symbols-outlined">verified_user</span>
                    <span className="font-medium text-sm">Compliance</span>
                </NavLink>
            </div>

            <div className="p-4 border-t border-border-light dark:border-border-dark">
                <button className="w-full flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium text-red-500 hover:bg-red-50 dark:hover:bg-red-500/10 rounded-lg transition-colors">
                    <span className="material-symbols-outlined text-lg">logout</span>
                    Sign Out
                </button>
            </div>
        </aside>
    );
};

export default Sidebar;
