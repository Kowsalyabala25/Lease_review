import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { DashboardPage } from './pages/DashboardPage';
import { NewReviewPage } from './pages/NewReviewPage';
import { ReviewReportPage } from './pages/ReviewReportPage';
import { ClauseViewerPage } from './pages/ClauseViewerPage';
import { CompanyStandardsPage } from './pages/CompanyStandardsPage';
import { HistoryPage } from './pages/HistoryPage';
import { LeaseComparePage } from './pages/LeaseComparePage';

export const App: React.FC = () => {
  return (
    <Router>
      <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
        <Navbar />
        <main className="flex-1 pb-16">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/new" element={<NewReviewPage />} />
            <Route path="/reviews/:reviewId" element={<ReviewReportPage />} />
            <Route path="/reviews/:reviewId/viewer" element={<ClauseViewerPage />} />
            <Route path="/compare" element={<LeaseComparePage />} />
            <Route path="/standards" element={<CompanyStandardsPage />} />
            <Route path="/history" element={<HistoryPage />} />
          </Routes>
        </main>
        <footer className="border-t border-slate-800 py-6 text-center text-xs text-slate-500">
          <p>Legal Operations Lease Review Assistant • Track ID: PS05</p>
          <p className="mt-1 text-[11px] text-amber-500/70">
            Disclaimer: AI review flags deviations and evidence for human adjudication. Never replaces professional legal counsel.
          </p>
        </footer>
      </div>
    </Router>
  );
};

export default App;
