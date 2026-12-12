import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import MainLayout from './layouts/MainLayout';
import HistoryLog from './pages/HistoryLog';
import Dashboard from './pages/Dashboard';
import Inspections from './pages/Inspections';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<MainLayout />}>
          <Route index element={<Navigate to="/inspections" replace />} />
          <Route path="inspections" element={<Inspections />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="history" element={<HistoryLog />} />
          {/* Fallback routes for demo purposes */}
          <Route path="*" element={<Navigate to="/inspections" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
