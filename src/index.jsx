import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import './styles/index.css';
import './styles/tailwind.css';
import App from './App';
import Dashboard from './pages/Dashboard';
import Targets from './pages/Targets';
import Lookups from './pages/Lookups';
import Cases from './pages/Cases';
import Profile from './pages/Profile';
import Settings from './pages/Settings';
import InsightsPage from './pages/InsightsPage';
import DownloadsPage from './pages/DownloadsPage';
import FollowsPage from './pages/FollowsPage';
import SentimentPage from './pages/SentimentPage';
import CreditsPage from './pages/CreditsPage';
import ToolsPage from './pages/ToolsPage';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <Router>
      <Routes>
        <Route path="/" element={<App />}>
          <Route index element={<Dashboard />} />
          <Route path="/targets" element={<Targets />} />
          <Route path="/lookups" element={<Lookups />} />
          <Route path="/cases" element={<Cases />} />
          <Route path="/profile/:id" element={<Profile />} />
          <Route path="/downloads" element={<DownloadsPage />} />
          <Route path="/follows" element={<FollowsPage />} />
          <Route path="/insights" element={<InsightsPage />} />
          <Route path="/sentiment" element={<SentimentPage />} />
          <Route path="/credits" element={<CreditsPage />} />
          <Route path="/tools" element={<ToolsPage />} />
          <Route path="/settings" element={<Settings />} />
        </Route>
      </Routes>
    </Router>
  </React.StrictMode>
);
