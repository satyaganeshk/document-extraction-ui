import React, { useState, useEffect } from 'react';
import './App.css';
import axios from 'axios';
import PdfValidator from './components/PdfValidator';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const STORAGE_KEY = 'docui_images_data';

function App() {
  const [activeTab, setActiveTab] = useState('extraction'); // 'extraction' or 'comparison'
  const [pages, setPages] = useState([]);
  const [, setUploading] = useState(false);
  const [error, setError] = useState(null);

  const defaultTemplate = {
    contract_id: "",
    seller_names: "",
    purchase_price: "",
    isSignaturePresent: false,
    classification: "",
    confidence_score: 0,
    visual_reasoning: ""
  };

  // Load from localStorage on mount
  useEffect(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        setPages(parsed);
      } catch (err) {
        console.error('Failed to load from localStorage:', err);
      }
    }
  }, []);

  // Save to localStorage whenever pages change
  useEffect(() => {
    if (pages.length > 0) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(pages));
    }
  }, [pages]);

  const handleFilesChange = async (e) => {
    const selectedFiles = Array.from(e.target.files);
    if (selectedFiles.length === 0) return;

    setUploading(true);
    setError(null);

    try {
      // Filter only image files
      const imageFiles = selectedFiles.filter(file => {
        const isImage = file.type.startsWith('image/');
        return isImage;
      });

      if (imageFiles.length === 0) {
        setError('No valid image files found. Please select image files (PNG, JPG, JPEG, GIF, etc.)');
        setUploading(false);
        // Reset input value
        e.target.value = '';
        return;
      }

      // Sort files by name for consistent ordering
      imageFiles.sort((a, b) => a.name.localeCompare(b.name));

      // Create page objects with image preview URLs
      const newPages = imageFiles.map((file, index) => ({
        id: Date.now() + index,
        fileName: file.name,
        filePath: file.webkitRelativePath || file.name,
        file: file,
        imageUrl: URL.createObjectURL(file),
        blankJson: JSON.stringify(defaultTemplate, null, 2),
        originalBlankJson: JSON.stringify(defaultTemplate, null, 2),
        extractedJson: null,
        loading: false,
        error: null,
        templateChanged: false
      }));

      setPages(prev => [...prev, ...newPages]);
      
      // Show success message
      const skipped = selectedFiles.length - imageFiles.length;
      if (skipped > 0) {
        setError(`Loaded ${imageFiles.length} image(s). Skipped ${skipped} non-image file(s).`);
        setTimeout(() => setError(null), 5000);
      }
    } catch (err) {
      setError('Failed to process images: ' + err.message);
    } finally {
      setUploading(false);
      // Reset the input value to allow re-uploading the same files
      e.target.value = '';
    }
  };

  const extractSinglePage = async (pageId) => {
    const page = pages.find(p => p.id === pageId);
    if (!page) return;

    // Update loading state
    setPages(prev => prev.map(p => 
      p.id === pageId ? { ...p, loading: true, error: null } : p
    ));

    try {
      const formData = new FormData();
      formData.append('file', page.file);
      
      // Validate and append JSON template
      try {
        JSON.parse(page.blankJson);
        formData.append('template', page.blankJson);
      } catch (err) {
        throw new Error('Invalid JSON template');
      }

      const response = await axios.post(`${API_URL}/extract`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      // Update with extracted data
      setPages(prev => prev.map(p => 
        p.id === pageId ? { 
          ...p, 
          extractedJson: JSON.stringify(response.data, null, 2),
          originalBlankJson: p.blankJson,
          templateChanged: false,
          loading: false 
        } : p
      ));
    } catch (err) {
      setPages(prev => prev.map(p => 
        p.id === pageId ? { 
          ...p, 
          loading: false, 
          error: err.response?.data?.detail || err.message || 'Extraction failed'
        } : p
      ));
    }
  };

  const extractAllPages = async () => {
    const pagesToExtract = pages.filter(p => !p.extractedJson && !p.loading);
    
    if (pagesToExtract.length === 0) {
      setError('No pages to extract or all already extracted');
      return;
    }

    // Set all to loading
    setPages(prev => prev.map(p => 
      !p.extractedJson ? { ...p, loading: true, error: null } : p
    ));

    try {
      // Use Promise.all to call API for all pages
      const promises = pagesToExtract.map(async (page) => {
        const formData = new FormData();
        formData.append('file', page.file);
        
        try {
          JSON.parse(page.blankJson);
          formData.append('template', page.blankJson);
        } catch (err) {
          throw new Error('Invalid JSON template for ' + page.fileName);
        }

        const response = await axios.post(`${API_URL}/extract`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        });

        return {
          id: page.id,
          data: response.data,
          error: null
        };
      });

      const results = await Promise.all(promises);

      // Update all pages with results
      setPages(prev => prev.map(p => {
        const result = results.find(r => r.id === p.id);
        if (result) {
          return {
            ...p,
            extractedJson: JSON.stringify(result.data, null, 2),
            originalBlankJson: p.blankJson,
            templateChanged: false,
            loading: false,
            error: result.error
          };
        }
        setError(null);
        return p;
      }));

    } catch (err) {
      setError('Failed to extract all pages: ' + err.message);
      // Reset loading states
      setPages(prev => prev.map(p => ({ ...p, loading: false })));
    }
  };

  const updateBlankJson = (pageId, newJson) => {
    setPages(prev => prev.map(p => {
      if (p.id === pageId) {
        const hasChanged = newJson !== p.originalBlankJson;
        return { ...p, blankJson: newJson, templateChanged: hasChanged };
      }
      return p;
    }));
  };

  const removePage = (pageId) => {
    setPages(prev => {
      const updated = prev.filter(p => p.id !== pageId);
      if (updated.length === 0) {
        localStorage.removeItem(STORAGE_KEY);
      }
      return updated;
    });
  };

  const clearAll = () => {
    setPages([]);
    localStorage.removeItem(STORAGE_KEY);
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const downloadJSON = (text, fileName) => {
    const dataBlob = new Blob([text], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = fileName || 'extracted_data.json';
    link.click();
    URL.revokeObjectURL(url);
  };

  const renderExtractedDataTable = (jsonString) => {
    try {
      const data = JSON.parse(jsonString);
      
      const renderValue = (value) => {
        if (value === null) return 'null';
        if (value === undefined) return 'undefined';
        if (typeof value === 'boolean') return value.toString();
        if (typeof value === 'object') return JSON.stringify(value, null, 2);
        return String(value);
      };

      return (
        <div className="json-table-container">
          <table className="json-table">
            <thead>
              <tr>
                <th>Key</th>
                <th>Value</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data).map(([key, value]) => (
                <tr key={key}>
                  <td className="table-key">{key}</td>
                  <td className="table-value">{renderValue(value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    } catch (err) {
      return <div className="json-error">Invalid JSON: {err.message}</div>;
    }
  };

  return (
    <div className="App">
      <div className="container">
        <header className="header">
          <h1>
            <img src="/DocumentAI.png" alt="Logo" className="header-logo" />
            Document AI Extraction & Comparison
          </h1>
          <p>Extract structured data from images and compare PDF documents</p>
        </header>

        {/* Tab Switcher */}
        <div className="main-tabs">
          <button
            className={`main-tab ${activeTab === 'extraction' ? 'active' : ''}`}
            onClick={() => setActiveTab('extraction')}
          >
            📄 Image Extraction
          </button>
          <button
            className={`main-tab ${activeTab === 'comparison' ? 'active' : ''}`}
            onClick={() => setActiveTab('comparison')}
          >
            ✓ PDF Validator
          </button>
        </div>

        {/* Image Extraction Tab */}
        {activeTab === 'extraction' && (
          <>
            <div className="upload-bar">
              <div className="upload-controls">
            <label htmlFor="file-upload" className="file-label-button">
              <input
                type="file"
                id="file-upload"
                accept="image/*"
                multiple
                onChange={handleFilesChange}
                onClick={(e) => { e.target.value = null; }}
                className="file-input-hidden"
              />
              📤 Upload Images
            </label>

            <label htmlFor="folder-upload" className="file-label-button folder-button">
              <input
                type="file"
                id="folder-upload"
                webkitdirectory=""
                directory=""
                multiple
                onChange={handleFilesChange}
                onClick={(e) => { e.target.value = null; }}
                className="file-input-hidden"
              />
              📁 Upload Folder
            </label>
            
            {pages.length > 0 && (
              <>
                <button
                  onClick={extractAllPages}
                  className="btn-extract-all"
                  disabled={pages.every(p => p.extractedJson || p.loading)}
                >
                  🚀 Extract All
                </button>
                <button
                  onClick={clearAll}
                  className="btn-clear-all"
                >
                  🗑️ Clear All
                </button>
                <span className="pages-count">
                  {pages.length} page{pages.length !== 1 ? 's' : ''} loaded
                </span>
              </>
            )}
          </div>
          
          {error && (
            <div className="error-message">
              <strong>Error:</strong> {error}
            </div>
          )}
        </div>

        <div className="pages-container">
          {pages.length === 0 ? (
            <div className="empty-state">
              <p>📁 No images uploaded yet</p>
              <p>Click "Upload Images" to select multiple files or "Upload Folder" to upload an entire folder</p>
              <div className="supported-formats">
                <small>Supported formats: PNG, JPG, JPEG, GIF, WebP, BMP, SVG</small>
              </div>
            </div>
          ) : (
            pages.map((page, index) => (
              <div key={page.id} className="page-card">
                <div className="page-header">
                  <div className="page-title">
                    <h3>Page {index + 1}: {page.fileName}</h3>
                    {page.filePath !== page.fileName && (
                      <span className="file-path">{page.filePath}</span>
                    )}
                  </div>
                  <button
                    onClick={() => removePage(page.id)}
                    className="btn-remove"
                    title="Remove this page"
                  >
                    ✕
                  </button>
                </div>

                <div className="page-content">
                  {/* Left: Image */}
                  <div className="image-section">
                    <img 
                      src={page.imageUrl} 
                      alt={page.fileName}
                      className="page-image"
                    />
                  </div>

                  {/* Middle: Blank JSON Template */}
                  <div className="json-section">
                    <div className="json-header">
                      <h4>JSON Template</h4>
                    </div>
                    <textarea
                      value={page.blankJson}
                      onChange={(e) => updateBlankJson(page.id, e.target.value)}
                      className="json-textarea"
                      placeholder="Enter JSON template"
                      disabled={page.loading}
                    />
                    <button
                      onClick={() => extractSinglePage(page.id)}
                      className="btn-extract-single"
                      disabled={page.loading || (page.extractedJson && !page.templateChanged)}
                    >
                      {page.loading ? '⏳ Extracting...' : page.templateChanged ? '🔄 Re-Extract' : page.extractedJson ? '✓ Extracted' : '🔍 Extract'}
                    </button>
                    {page.templateChanged && (
                      <div className="template-changed-notice">
                        Template modified - click to re-extract
                      </div>
                    )}
                    {page.error && (
                      <div className="page-error">
                        {page.error}
                      </div>
                    )}
                  </div>

                  {/* Right: Extracted JSON */}
                  <div className="json-section">
                    <div className="json-header">
                      <h4>Extracted Data</h4>
                      {page.extractedJson && (
                        <div className="json-actions">
                          <button
                            onClick={() => copyToClipboard(page.extractedJson)}
                            className="btn-icon"
                            title="Copy to clipboard"
                          >
                            📋
                          </button>
                          <button
                            onClick={() => downloadJSON(page.extractedJson, `${page.fileName}_extracted.json`)}
                            className="btn-icon"
                            title="Download JSON"
                          >
                            💾
                          </button>
                        </div>
                      )}
                    </div>
                    {page.extractedJson ? (
                      renderExtractedDataTable(page.extractedJson)
                    ) : (
                      <div className="json-placeholder">
                        {page.loading ? 'Extracting...' : 'No data extracted yet'}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
          </>
        )}

        {/* PDF Validation Tab */}
        {activeTab === 'comparison' && (
          <div className="comparison-tab-content">
            <PdfValidator />
          </div>
        )}
      </div>
    </div>
  );
}

export default App;

