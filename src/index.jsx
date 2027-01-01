import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import './styles/index.css';
import './styles/responsive.css';
import App from './App';
import Dashboard from './pages/Dashboard';
import Targets from './pages/Targets';
import Profile from './pages/Profile';
import Settings from './pages/Settings';
import SignIn from './pages/SignIn';
import Insights from './pages/Insights';
import Sentiment from './pages/Sentiment';
import CheckoutPage from './pages/CheckoutPage';
import FreeTools from './pages/FreeTools';
import Logs from './pages/Logs';
import Metrics from './pages/Metrics';
import Webhooks from './pages/Webhooks';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <ThemeProvider>
      <AuthProvider>
        <Router>
          <Routes>
            <Route path="/signin" element={<SignIn />} />
            <Route path="/" element={<App />}>
              <Route index element={<Dashboard />} />
              <Route path="/targets" element={<Targets />} />
              <Route path="/profile/:id" element={<Profile />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/insights" element={<Insights />} />
              <Route path="/sentiment" element={<Sentiment />} />
              <Route path="/credits" element={<CheckoutPage />} />
              <Route path="/free-tools" element={<FreeTools />} />
              <Route path="/logs" element={<Logs />} />
              <Route path="/metrics" element={<Metrics />} />
              <Route path="/webhooks" element={<Webhooks />} />
            </Route>
          </Routes>
        </Router>
      </AuthProvider>
    </ThemeProvider>
  </React.StrictMode>
);
