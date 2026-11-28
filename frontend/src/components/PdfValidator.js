import React, { useState } from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import axios from 'axios';
import './PdfValidator.css';
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';

// Set up PDF.js worker - matches installed version
pdfjs.GlobalWorkerOptions.workerSrc = `https://unpkg.com/pdfjs-dist@3.11.174/build/pdf.worker.min.js`;

const PdfValidator = () => {
  const [mainPdf, setMainPdf] = useState(null);
  const [validatePdf, setValidatePdf] = useState(null);
  const [mainPdfFile, setMainPdfFile] = useState(null);
  const [validatePdfFile, setValidatePdfFile] = useState(null);
  const [mainNumPages, setMainNumPages] = useState(null);
  const [validateNumPages, setValidateNumPages] = useState(null);
  const [mainPageNum, setMainPageNum] = useState(1);
  const [validatePageNum, setValidatePageNum] = useState(1);
  const [validating, setValidating] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');

  const handleMainPdfChange = (event) => {
    const file = event.target.files[0];
    if (file && file.type === 'application/pdf') {
      setMainPdfFile(file);
      setMainPdf(URL.createObjectURL(file));
      setError('');
    } else {
      setError('Please select a valid PDF file for Main PDF');
    }
  };

  const handleValidatePdfChange = (event) => {
    const file = event.target.files[0];
    if (file && file.type === 'application/pdf') {
      setValidatePdfFile(file);
      setValidatePdf(URL.createObjectURL(file));
      setError('');
    } else {
      setError('Please select a valid PDF file for Validation PDF');
    }
  };

  const handleValidate = async () => {
    if (!mainPdfFile || !validatePdfFile) {
      setError('Please upload both PDFs');
      return;
    }

    setValidating(true);
    setError('');
    setResults(null);

    try {
      const formData = new FormData();
      formData.append('main_pdf', mainPdfFile);
      formData.append('validate_pdf', validatePdfFile);

      const response = await axios.post(
        'http://localhost:8000/validate-pdfs',
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          timeout: 300000 // 5 minutes
        }
      );

      setResults(response.data);
    } catch (err) {
      console.error('Validation error:', err);
      setError(err.response?.data?.detail || err.message || 'Validation failed');
    } finally {
      setValidating(false);
    }
  };

  const handleReset = () => {
    setMainPdf(null);
    setValidatePdf(null);
    setMainPdfFile(null);
    setValidatePdfFile(null);
    setMainNumPages(null);
    setValidateNumPages(null);
    setMainPageNum(1);
    setValidatePageNum(1);
    setResults(null);
    setError('');
  };

  return (
    <div className="pdf-validator">
      <div className="validator-header">
        <h1>📄 PDF Validator</h1>
        <p>Upload two PDFs to validate if they match</p>
      </div>

      {!results ? (
        <>
          <div className="pdf-viewers-container">
            {/* Main PDF Viewer */}
            <div className="pdf-viewer-section">
              <h2>Main PDF (Reference)</h2>
              <div className="upload-section">
                <input
                  type="file"
                  accept=".pdf"
                  onChange={handleMainPdfChange}
                  id="main-pdf-input"
                />
                <label htmlFor="main-pdf-input" className="upload-btn">
                  {mainPdfFile ? '✓ ' + mainPdfFile.name : '📤 Upload Main PDF'}
                </label>
              </div>

              {mainPdf && (
                <div className="pdf-display">
                  <Document
                    file={mainPdf}
                    onLoadSuccess={({ numPages }) => setMainNumPages(numPages)}
                    className="pdf-document"
                  >
                    <Page pageNumber={mainPageNum} width={500} />
                  </Document>
                  {mainNumPages && (
                    <div className="page-controls">
                      <button
                        onClick={() => setMainPageNum(Math.max(1, mainPageNum - 1))}
                        disabled={mainPageNum <= 1}
                      >
                        ← Previous
                      </button>
                      <span>Page {mainPageNum} of {mainNumPages}</span>
                      <button
                        onClick={() => setMainPageNum(Math.min(mainNumPages, mainPageNum + 1))}
                        disabled={mainPageNum >= mainNumPages}
                      >
                        Next →
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Validation PDF Viewer */}
            <div className="pdf-viewer-section">
              <h2>Validation PDF</h2>
              <div className="upload-section">
                <input
                  type="file"
                  accept=".pdf"
                  onChange={handleValidatePdfChange}
                  id="validate-pdf-input"
                />
                <label htmlFor="validate-pdf-input" className="upload-btn">
                  {validatePdfFile ? '✓ ' + validatePdfFile.name : '📤 Upload Validation PDF'}
                </label>
              </div>

              {validatePdf && (
                <div className="pdf-display">
                  <Document
                    file={validatePdf}
                    onLoadSuccess={({ numPages }) => setValidateNumPages(numPages)}
                    className="pdf-document"
                  >
                    <Page pageNumber={validatePageNum} width={500} />
                  </Document>
                  {validateNumPages && (
                    <div className="page-controls">
                      <button
                        onClick={() => setValidatePageNum(Math.max(1, validatePageNum - 1))}
                        disabled={validatePageNum <= 1}
                      >
                        ← Previous
                      </button>
                      <span>Page {validatePageNum} of {validateNumPages}</span>
                      <button
                        onClick={() => setValidatePageNum(Math.min(validateNumPages, validatePageNum + 1))}
                        disabled={validatePageNum >= validateNumPages}
                      >
                        Next →
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {error && <div className="error-message">{error}</div>}

          <div className="action-buttons">
            <button
              className="validate-btn"
              onClick={handleValidate}
              disabled={!mainPdfFile || !validatePdfFile || validating}
            >
              {validating ? '⏳ Validating...' : '✓ Validate PDFs'}
            </button>
            {(mainPdfFile || validatePdfFile) && (
              <button className="reset-btn" onClick={handleReset}>
                🔄 Reset
              </button>
            )}
          </div>
        </>
      ) : (
        <div className="results-container">
          <div className={`results-header ${results.overall_valid ? 'valid' : 'invalid'}`}>
            <h2>
              {results.overall_valid ? '✅ Validation Passed' : '❌ Validation Failed'}
            </h2>
            <p>
              {results.valid_pages} of {results.total_pages} pages validated successfully
            </p>
          </div>

          <div className="page-results">
            <h3>Page-by-Page Comparison:</h3>
            {results.page_results.map((pageResult) => (
              <div
                key={pageResult.page}
                className={`page-comparison-row ${pageResult.valid ? 'valid' : 'invalid'}`}
              >
                <div className="comparison-page-header">
                  <h4>Page {pageResult.page}</h4>
                  <span className={`status-badge ${pageResult.valid ? 'valid' : 'invalid'}`}>
                    {pageResult.valid ? '✓ Validated' : '✗ Not Validated'}
                  </span>
                </div>
                
                <div className="comparison-three-columns">
                  {/* Column 1: Main PDF Image */}
                  <div className="comparison-column main-pdf-column">
                    <h5>Main PDF</h5>
                    {pageResult.main_image ? (
                      <img 
                        src={`data:image/png;base64,${pageResult.main_image}`} 
                        alt={`Main PDF Page ${pageResult.page}`}
                        className="comparison-page-image"
                      />
                    ) : (
                      <div className="no-image">Page not available</div>
                    )}
                  </div>

                  {/* Column 2: Validation PDF Image */}
                  <div className="comparison-column validate-pdf-column">
                    <h5>Validation PDF</h5>
                    {pageResult.validate_image ? (
                      <img 
                        src={`data:image/png;base64,${pageResult.validate_image}`} 
                        alt={`Validation PDF Page ${pageResult.page}`}
                        className="comparison-page-image"
                      />
                    ) : (
                      <div className="no-image">Page not available</div>
                    )}
                  </div>

                  {/* Column 3: Result */}
                  <div className="comparison-column result-column">
                    <h5>Validation Result</h5>
                    <div className="result-content">
                      <div className={`result-status ${pageResult.valid ? 'valid' : 'invalid'}`}>
                        {pageResult.valid ? (
                          <>
                            <div className="status-icon">✅</div>
                            <div className="status-text">Pages Match</div>
                          </>
                        ) : (
                          <>
                            <div className="status-icon">❌</div>
                            <div className="status-text">Pages Don't Match</div>
                          </>
                        )}
                      </div>
                      
                      <div className="result-reason">
                        <strong>Reason:</strong>
                        <p>{pageResult.reason}</p>
                      </div>

                      {pageResult.differences && pageResult.differences.length > 0 && (
                        <div className="result-differences">
                          <strong>Differences Found:</strong>
                          <ul>
                            {pageResult.differences.map((diff, idx) => (
                              <li key={idx}>{diff}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="action-buttons">
            <button className="reset-btn" onClick={handleReset}>
              🔄 Validate New PDFs
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default PdfValidator;

