import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import LandingPage from './pages/LandingPage';
import ClassifierTimelinePage from './pages/ClassifierTimelinePage';
import DashboardPage from './pages/DashboardPage';
import DatasetBuilderPage from './pages/DatasetBuilderPage';
import ArchitecturePage from './pages/ArchitecturePage';
import DocumentationPage from './pages/DocumentationPage';
import AboutPage from './pages/AboutPage';

export default function App() {
  return (
    <div className="min-h-screen flex flex-col justify-between bg-slate-950 text-slate-100 font-sans">
      <Navbar />
      <main className="flex-grow max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 pt-8">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/classifier-timeline" element={<ClassifierTimelinePage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/dataset-builder" element={<DatasetBuilderPage />} />
          <Route path="/architecture" element={<ArchitecturePage />} />
          <Route path="/documentation" element={<DocumentationPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
