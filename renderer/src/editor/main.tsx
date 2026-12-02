import React from 'react';
import { createRoot } from 'react-dom/client';
import { FrameEditor } from './FrameEditor';

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <FrameEditor />
  </React.StrictMode>
);
