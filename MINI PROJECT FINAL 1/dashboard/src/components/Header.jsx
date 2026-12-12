import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';

const Header = () => {
    const location = useLocation();

    // Dynamic breadcrumb basic logic
    const path = location.pathname.replace('/', '');
    const title = path.charAt(0).toUpperCase() + path.slice(1) || 'History Log';

    const [currentTime, setCurrentTime] = useState(new Date());

    useEffect(() => {
        const timer = setInterval(() => setCurrentTime(new Date()), 1000);
        return () => clearInterval(timer);
    }, []);

    // Theme Toggle Logic
    const [theme, setTheme] = useState(localStorage.getItem('theme') || 'dark');

    useEffect(() => {
        if (theme === 'dark') {
            document.documentElement.classList.add('dark');
        } else {
            document.documentElement.classList.remove('dark');
        }
        localStorage.setItem('theme', theme);
    }, [theme]);

    const toggleTheme = () => {
        setTheme(theme === 'dark' ? 'light' : 'dark');
    };

    return (
        <header className="h-16 flex items-center justify-between px-8 border-b border-border-light dark:border-border-dark bg-card-light dark:bg-card-dark bg-opacity-90 dark:bg-opacity-90 backdrop-blur z-10">
            <div className="flex items-center gap-4 text-sm text-text-secondary-light dark:text-text-secondary-dark">
                <span className="material-symbols-outlined text-lg">home</span>
                <span>/</span>
                <span>Inspection Center A-12</span>
                <span>/</span>
                <span className="text-gray-900 dark:text-white font-medium">{title}</span>
            </div>
            <div className="flex items-center gap-4">
                <div className="relative group">
                    <span className="material-symbols-outlined text-text-secondary-light dark:text-text-secondary-dark text-2xl cursor-pointer hover:text-primary transition-colors">notifications</span>
                    <span className="absolute top-0 right-0 w-2 h-2 bg-red-500 rounded-full border-2 border-card-dark"></span>
                </div>

                <button
                    onClick={toggleTheme}
                    className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-white/5 text-text-secondary-light dark:text-text-secondary-dark transition-colors"
                >
                    <span className="material-symbols-outlined">
                        {theme === 'dark' ? 'light_mode' : 'dark_mode'}
                    </span>
                </button>

                <div className="h-6 w-px bg-border-light dark:bg-border-dark mx-2"></div>
                <span className="text-sm font-medium text-gray-900 dark:text-white">
                    {currentTime.toLocaleString('en-US', { 
                        month: 'short', 
                        day: 'numeric', 
                        year: 'numeric', 
                        hour: 'numeric', 
                        minute: '2-digit', 
                        hour12: true 
                    })}
                </span>
            </div>
        </header>
    );
};

export default Header;
