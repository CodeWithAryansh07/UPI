'use client';

import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import Image from 'next/image';
import { Upload, Shield, CheckCircle, XCircle, AlertTriangle, FileImage, Loader2 } from 'lucide-react';

interface ExtractedData {
  upi_id: string;
  transaction_id: string;
  amount: string;
  timestamp: string;
  merchant_name: string;
  payment_app: string;
}

interface MetadataAnalysis {
  has_exif: boolean;
  creation_time?: string | null;
  device_info?: string | null;
  software_used?: string | null;
  suspicious_software: boolean;
  file_format_anomalies: string[];
  error?: string;
}

interface AdvancedAnalysis {
  ml_analysis?: {
    tampered: boolean;
    anomaly_score: number;
    ml_confidence: number;
    features?: Record<string, unknown>;
    method: string;
    error?: string;
  };
  deep_learning_analysis?: {
    authenticity_score: number;
    tamper_probability: number;
    confidence_level: string;
    feature_analysis?: Record<string, unknown>;
    method: string;
    error?: string;
  };
  hash_analysis?: {
    similar_found: boolean;
    min_distance: number;
    hashes?: Record<string, string>;
    method: string;
    error?: string;
  };
  advanced_metrics?: {
    data_completeness: number;
    consistency_score: number;
    image_quality?: Record<string, unknown>;
    anomaly_analysis?: Record<string, unknown>;
    error?: string;
  };
}

interface AnalysisSummary {
  total_methods_used: number;
  high_confidence: boolean;
  critical_anomalies_found: number;
  data_completeness: number;
}

interface DetectionResult {
  status: 'genuine' | 'tampered' | 'error';
  confidence: number;
  extracted: ExtractedData;
  anomalies: string[];
  metadata_analysis: MetadataAnalysis;
  advanced_analysis?: AdvancedAnalysis;
  analysis_summary?: AnalysisSummary;
}

export default function Home() {
  const [result, setResult] = useState<DetectionResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploadedImage, setUploadedImage] = useState<string | null>(null);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setLoading(true);
    setResult(null);

    // Create preview
    const reader = new FileReader();
    reader.onload = () => setUploadedImage(reader.result as string);
    reader.readAsDataURL(file);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await axios.post<DetectionResult>(
        'http://localhost:8000/detect',
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        }
      );

      setResult(response.data);
    } catch (error: any) {
      console.error('Upload Error:', error);
      
      let errorMessage = 'Failed to connect to server. Make sure the backend is running.';
      
      if (error?.response) {
        // Server responded with error status
        if (error.response.status === 500) {
          errorMessage = 'Server processing error. Please try with a different image or check server logs.';
        } else if (error.response.status === 413) {
          errorMessage = 'Image file is too large. Please use an image smaller than 10MB.';
        } else if (error.response.status === 400) {
          errorMessage = 'Invalid image format. Please use PNG, JPG, or JPEG files.';
        } else {
          errorMessage = `Server error (${error.response.status}). Please try again.`;
        }
      } else if (error?.request) {
        // Request was made but no response received
        errorMessage = 'Cannot connect to server. Please ensure the backend is running on http://localhost:8000';
      }
      
      setResult({
        status: 'error',
        confidence: 0,
        extracted: {
          upi_id: '',
          transaction_id: '',
          amount: '',
          timestamp: '',
          merchant_name: '',
          payment_app: '',
        },
        anomalies: [errorMessage],
        metadata_analysis: {
          has_exif: false,
          suspicious_software: false,
          file_format_anomalies: [],
        },
      });
    } finally {
      setLoading(false);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.png', '.jpg', '.jpeg'],
    },
    multiple: false,
  });

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'genuine':
        return <CheckCircle className="w-8 h-8 text-green-500" />;
      case 'tampered':
        return <XCircle className="w-8 h-8 text-red-500" />;
      default:
        return <AlertTriangle className="w-8 h-8 text-yellow-500" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'genuine':
        return 'text-green-700 bg-green-50 border-green-200';
      case 'tampered':
        return 'text-red-700 bg-red-50 border-red-200';
      default:
        return 'text-yellow-700 bg-yellow-50 border-yellow-200';
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600';
    if (confidence >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center mb-4">
            <Shield className="w-12 h-12 text-indigo-600 mr-3" />
            <h1 className="text-4xl font-bold text-gray-900">UPI Screenshot Detector</h1>
          </div>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            AI-powered tool to detect fake or tampered UPI payment screenshots. 
            Upload an image to analyze its authenticity.
          </p>
        </div>

        <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Upload Section */}
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-lg p-6">
              <h2 className="text-2xl font-semibold text-gray-900 mb-4 flex items-center">
                <Upload className="w-6 h-6 mr-2" />
                Upload Screenshot
              </h2>

              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
                  isDragActive
                    ? 'border-indigo-400 bg-indigo-50'
                    : 'border-gray-300 hover:border-indigo-400 hover:bg-gray-50'
                }`}
              >
                <input {...getInputProps()} />
                <FileImage className="w-16 h-16 text-gray-400 mx-auto mb-4" />
                {isDragActive ? (
                  <p className="text-lg text-indigo-600">Drop the screenshot here...</p>
                ) : (
                  <div>
                    <p className="text-lg text-gray-600 mb-2">
                      Drag & drop a UPI screenshot here, or click to select
                    </p>
                    <p className="text-sm text-gray-500">
                      Supports PNG, JPG, JPEG formats
                    </p>
                  </div>
                )}
              </div>

              {uploadedImage && (
                <div className="mt-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Uploaded Image:</h3>
                  <Image
                    src={uploadedImage}
                    alt="Uploaded screenshot"
                    className="max-w-full h-auto rounded-lg border border-gray-200"
                    width={500}
                    height={300}
                    unoptimized
                  />
                </div>
              )}
            </div>
          </div>

          {/* Results Section */}
          <div className="space-y-6">
            {loading && (
              <div className="bg-white rounded-xl shadow-lg p-6">
                <div className="flex items-center justify-center space-x-3">
                  <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
                  <p className="text-lg text-gray-600">Analyzing screenshot...</p>
                </div>
              </div>
            )}

            {result && (
              <div className="bg-white rounded-xl shadow-lg p-6">
                <h2 className="text-2xl font-semibold text-gray-900 mb-6 flex items-center">
                  <Shield className="w-6 h-6 mr-2" />
                  Analysis Results
                </h2>

                {/* Status */}
                <div className={`border rounded-lg p-4 mb-6 ${getStatusColor(result.status)}`}>
                  <div className="flex items-center space-x-3">
                    {getStatusIcon(result.status)}
                    <div>
                      <p className="text-lg font-semibold capitalize">{result.status}</p>
                      <p className={`text-lg font-bold ${getConfidenceColor(result.confidence)}`}>
                        Confidence: {(result.confidence * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>
                </div>

                {/* Enhanced Analysis Summary */}
                {result.analysis_summary && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Analysis Summary:</h3>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                      <div className="bg-blue-50 p-3 rounded-lg text-center">
                        <p className="text-2xl font-bold text-blue-600">{result.analysis_summary.total_methods_used}</p>
                        <p className="text-sm text-blue-700">Methods Used</p>
                      </div>
                      <div className={`p-3 rounded-lg text-center ${result.analysis_summary.high_confidence ? 'bg-green-50' : 'bg-yellow-50'}`}>
                        <p className={`text-2xl font-bold ${result.analysis_summary.high_confidence ? 'text-green-600' : 'text-yellow-600'}`}>
                          {result.analysis_summary.high_confidence ? '✓' : '⚠'}
                        </p>
                        <p className={`text-sm ${result.analysis_summary.high_confidence ? 'text-green-700' : 'text-yellow-700'}`}>
                          Confidence
                        </p>
                      </div>
                      <div className="bg-purple-50 p-3 rounded-lg text-center">
                        <p className="text-2xl font-bold text-purple-600">{Math.round(result.analysis_summary.data_completeness * 100)}%</p>
                        <p className="text-sm text-purple-700">Data Complete</p>
                      </div>
                      <div className={`p-3 rounded-lg text-center ${result.analysis_summary.critical_anomalies_found > 0 ? 'bg-red-50' : 'bg-green-50'}`}>
                        <p className={`text-2xl font-bold ${result.analysis_summary.critical_anomalies_found > 0 ? 'text-red-600' : 'text-green-600'}`}>
                          {result.analysis_summary.critical_anomalies_found}
                        </p>
                        <p className={`text-sm ${result.analysis_summary.critical_anomalies_found > 0 ? 'text-red-700' : 'text-green-700'}`}>
                          Critical Issues
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Advanced Analysis Results */}
                {result.advanced_analysis && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Advanced Analysis:</h3>
                    
                    {/* ML Analysis */}
                    {result.advanced_analysis.ml_analysis && !result.advanced_analysis.ml_analysis.error && (
                      <div className="mb-4 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-200">
                        <h4 className="font-semibold text-blue-900 mb-2">🤖 Machine Learning Analysis</h4>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-blue-700">Status: </span>
                            <span className={result.advanced_analysis.ml_analysis.tampered ? 'text-red-600 font-semibold' : 'text-green-600 font-semibold'}>
                              {result.advanced_analysis.ml_analysis.tampered ? 'Tampered' : 'Genuine'}
                            </span>
                          </div>
                          <div>
                            <span className="text-blue-700">ML Confidence: </span>
                            <span className="font-semibold">{(result.advanced_analysis.ml_analysis.ml_confidence * 100).toFixed(1)}%</span>
                          </div>
                          <div>
                            <span className="text-blue-700">Anomaly Score: </span>
                            <span className="font-mono">{result.advanced_analysis.ml_analysis.anomaly_score.toFixed(3)}</span>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Deep Learning Analysis */}
                    {result.advanced_analysis.deep_learning_analysis && !result.advanced_analysis.deep_learning_analysis.error && (
                      <div className="mb-4 p-4 bg-gradient-to-r from-purple-50 to-pink-50 rounded-lg border border-purple-200">
                        <h4 className="font-semibold text-purple-900 mb-2">🧠 Deep Learning Analysis</h4>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-purple-700">Authenticity: </span>
                            <span className="font-semibold text-green-600">{(result.advanced_analysis.deep_learning_analysis.authenticity_score * 100).toFixed(1)}%</span>
                          </div>
                          <div>
                            <span className="text-purple-700">Tamper Probability: </span>
                            <span className="font-semibold text-red-600">{(result.advanced_analysis.deep_learning_analysis.tamper_probability * 100).toFixed(1)}%</span>
                          </div>
                          <div>
                            <span className="text-purple-700">Confidence Level: </span>
                            <span className="font-semibold capitalize">{result.advanced_analysis.deep_learning_analysis.confidence_level}</span>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Hash Analysis */}
                    {result.advanced_analysis.hash_analysis && !result.advanced_analysis.hash_analysis.error && (
                      <div className="mb-4 p-4 bg-gradient-to-r from-green-50 to-teal-50 rounded-lg border border-green-200">
                        <h4 className="font-semibold text-green-900 mb-2">🔍 Perceptual Hash Analysis</h4>
                        <div className="text-sm">
                          <div className="mb-2">
                            <span className="text-green-700">Similar Image Found: </span>
                            <span className={`font-semibold ${result.advanced_analysis.hash_analysis.similar_found ? 'text-red-600' : 'text-green-600'}`}>
                              {result.advanced_analysis.hash_analysis.similar_found ? 'Yes (Possible Reuse)' : 'No'}
                            </span>
                          </div>
                          {result.advanced_analysis.hash_analysis.min_distance !== Infinity && (
                            <div>
                              <span className="text-green-700">Hash Distance: </span>
                              <span className="font-mono">{result.advanced_analysis.hash_analysis.min_distance.toFixed(2)}</span>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Advanced Metrics */}
                    {result.advanced_analysis.advanced_metrics && (
                      <div className="p-4 bg-gradient-to-r from-gray-50 to-slate-50 rounded-lg border border-gray-200">
                        <h4 className="font-semibold text-gray-900 mb-2">📊 Advanced Metrics</h4>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-gray-700">Data Completeness: </span>
                            <span className="font-semibold">{(result.advanced_analysis.advanced_metrics.data_completeness * 100).toFixed(1)}%</span>
                          </div>
                          <div>
                            <span className="text-gray-700">Consistency Score: </span>
                            <span className="font-semibold">{(result.advanced_analysis.advanced_metrics.consistency_score * 100).toFixed(1)}%</span>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}
                <div className="mb-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Extracted Information:</h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm font-medium text-gray-500">UPI ID</p>
                      <p className="text-sm text-gray-900">{result.extracted.upi_id || 'Not found'}</p>
                    </div>
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm font-medium text-gray-500">Transaction ID</p>
                      <p className="text-sm text-gray-900">{result.extracted.transaction_id || 'Not found'}</p>
                    </div>
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm font-medium text-gray-500">Amount</p>
                      <p className="text-sm text-gray-900">{result.extracted.amount || 'Not found'}</p>
                    </div>
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm font-medium text-gray-500">Timestamp</p>
                      <p className="text-sm text-gray-900">{result.extracted.timestamp || 'Not found'}</p>
                    </div>
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm font-medium text-gray-500">Merchant</p>
                      <p className="text-sm text-gray-900">{result.extracted.merchant_name || 'Not found'}</p>
                    </div>
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm font-medium text-gray-500">Payment App</p>
                      <p className="text-sm text-gray-900">{result.extracted.payment_app || 'Not detected'}</p>
                    </div>
                  </div>
                </div>

                {/* Anomalies */}
                {result.anomalies.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Detected Issues:</h3>
                    <ul className="space-y-2">
                      {result.anomalies.map((anomaly, index) => (
                        <li key={index} className="flex items-start space-x-2">
                          <AlertTriangle className="w-4 h-4 text-yellow-500 mt-0.5 flex-shrink-0" />
                          <span className="text-sm text-gray-700">{anomaly}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Metadata Analysis */}
                {Object.keys(result.metadata_analysis).length > 0 && (
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Metadata Analysis:</h3>
                    <div className="bg-gray-50 p-4 rounded-lg">
                      <pre className="text-xs text-gray-600 whitespace-pre-wrap">
                        {JSON.stringify(result.metadata_analysis, null, 2)}
                      </pre>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Info Panel */}
            <div className="bg-white rounded-xl shadow-lg p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">How it works:</h3>
              <ul className="space-y-3 text-sm text-gray-600">
                <li className="flex items-start space-x-2">
                  <div className="w-2 h-2 bg-indigo-500 rounded-full mt-2 flex-shrink-0"></div>
                  <span>OCR extracts text from the screenshot</span>
                </li>
                <li className="flex items-start space-x-2">
                  <div className="w-2 h-2 bg-indigo-500 rounded-full mt-2 flex-shrink-0"></div>
                  <span>AI analyzes pixel patterns for tampering</span>
                </li>
                <li className="flex items-start space-x-2">
                  <div className="w-2 h-2 bg-indigo-500 rounded-full mt-2 flex-shrink-0"></div>
                  <span>Metadata is checked for editing software traces</span>
                </li>
                <li className="flex items-start space-x-2">
                  <div className="w-2 h-2 bg-indigo-500 rounded-full mt-2 flex-shrink-0"></div>
                  <span>Transaction data is validated for consistency</span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
