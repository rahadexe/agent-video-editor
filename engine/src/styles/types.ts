import React from 'react';

export interface VideoStylePalette {
  canvasPrimary: string;
  canvasSecondary: string;
  ink: string;
  muted: string;
  primary: string;
  accent: string;
  positive: string;
  negative: string;
  highlight?: string;
}

export interface VideoStyleDefinition {
  id: string;
  name: string;
  palette: VideoStylePalette;
  Backdrop: React.FC<{frame: number; variant?: 'intro' | 'body'}>;
}
