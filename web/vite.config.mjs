import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// JS config avoids TS config bundling on Windows setups where spawning the bundler is blocked (EPERM).
export default defineConfig({
  plugins: [react()],
});

