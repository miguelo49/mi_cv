interface Props {
  stepLabel: string;
}

export default function PdfLoadingOverlay({ stepLabel }: Props) {
  return (
    <div className="pdf-loading-overlay" role="status" aria-live="polite">
      <div className="pdf-loading-stage">
        <div className="pdf-loading-logo" aria-hidden="true">
          <img src="/logo_cv.svg" alt="" width={120} height={120} />
        </div>
        <div className="pdf-loading-hourglass" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="40" height="40" fill="currentColor">
            <path d="M6 2h12v2l-4.5 5.5L18 15v2H6v-2l4.5-5.5L6 4V2zm2.8 2l3.2 3.9L15.2 4H8.8zM8.8 15l3.2-3.9L15.2 15H8.8z" />
          </svg>
        </div>
      </div>
      <p className="pdf-loading-label">{stepLabel}…</p>
    </div>
  );
}
