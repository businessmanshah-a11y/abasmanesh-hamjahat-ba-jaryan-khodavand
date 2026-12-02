import React from 'react';
import ReactDOM from 'react-dom/client';
import ExercisesApp from './ExercisesApp';
import './index.css';

const rootElement = document.getElementById('root');
if (rootElement) {
  ReactDOM.createRoot(rootElement).render(
    <React.StrictMode>
      <ExercisesApp />
    </React.StrictMode>
  );
}
