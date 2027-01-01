import React, { createContext, useState, useEffect } from 'react';

export const ThemeContext = createContext();

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState('light');
  const [colors, setColors] = useState(getLightColors());

  useEffect(() => {
    // Check user preference
    const saved = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const initialTheme = saved || (prefersDark ? 'dark' : 'light');

    setTheme(initialTheme);
    setColors(initialTheme === 'dark' ? getDarkColors() : getLightColors());
    document.documentElement.style.setProperty('data-theme', initialTheme);
  }, []);

  const toggleTheme = () => {
    const newTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(newTheme);
    setColors(newTheme === 'dark' ? getDarkColors() : getLightColors());
    localStorage.setItem('theme', newTheme);
    document.documentElement.style.setProperty('data-theme', newTheme);
  };

  const value = {
    theme,
    colors,
    toggleTheme,
    isDark: theme === 'dark'
  };

  return (
    <ThemeContext.Provider value={value}>
      <div style={getThemeStyles(colors)}>
        {children}
      </div>
    </ThemeContext.Provider>
  );
}

function getLightColors() {
  return {
    background: '#ffffff',
    surface: '#f5f5f5',
    text: '#000000',
    textSecondary: '#666666',
    primary: '#007AFF',
    secondary: '#5AC8FA',
    success: '#34C759',
    warning: '#FF9500',
    error: '#FF3B30',
    border: '#e0e0e0',
    hover: '#f0f0f0'
  };
}

function getDarkColors() {
  return {
    background: '#1a1a1a',
    surface: '#2d2d2d',
    text: '#ffffff',
    textSecondary: '#aaaaaa',
    primary: '#0A84FF',
    secondary: '#64B5F6',
    success: '#30B0C0',
    warning: '#FF9500',
    error: '#FF453A',
    border: '#404040',
    hover: '#3d3d3d'
  };
}

function getThemeStyles(colors) {
  return {
    backgroundColor: colors.background,
    color: colors.text,
    '--primary-color': colors.primary,
    '--secondary-color': colors.secondary,
    '--success-color': colors.success,
    '--warning-color': colors.warning,
    '--error-color': colors.error,
    '--background-color': colors.background,
    '--surface-color': colors.surface,
    '--text-color': colors.text,
    '--text-secondary-color': colors.textSecondary,
    '--border-color': colors.border,
    '--hover-color': colors.hover
  };
}

export function useTheme() {
  return React.useContext(ThemeContext);
}
