import React, { useState, useEffect } from 'react';
import { 
  BarChart3, Upload, RefreshCw, MessageSquareText, 
  TrendingUp, Users, AlertTriangle, Download,
  LogOut, Calendar, Database
} from 'lucide-react';
import { adminAPI } from '../lib/api';

interface AdminPanelProps {
  adminToken: string;
  onLogout: () => void;
}

interface AdminSummary {
  total_queries: number;
  total_sessions: number;
  unresolved_count: number;
  avg_confidence: number;
  language_distribution: Record<string, number>;
  intent_distribution: Record<string, number>;
  recent_activity: Array<{
    session_id: string;
    user_text: string;
    reply_text: string;
    confidence: number;
    timestamp: string;
  }>;
}

interface LogEntry {
  id: number;
  session_id: string;
  user_text: string;
  detected_lang: string;
  reply_text: string;
  source: string;
  confidence: number;
  timestamp: string;
}

const AdminPanel: React.FC<AdminPanelProps> = ({ adminToken, onLogout }) => {
  const [activeTab, setActiveTab] = useState('overview');
  const [summary, setSummary] = useState<AdminSummary | null>(null);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [unresolved, setUnresolved] = useState<LogEntry[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadStatus, setUploadStatus] = useState('');

  // Load data on mount and tab change
  useEffect(() => {
    loadData();
  }, [activeTab]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      if (activeTab === 'overview') {
        const summaryData = await adminAPI.getSummary(adminToken);
        setSummary(summaryData);
      } else if (activeTab === 'logs') {
        const logsData = await adminAPI.getLogs(adminToken);
        setLogs(logsData.logs);
      } else if (activeTab === 'unresolved') {
        const unresolvedData = await adminAPI.getUnresolved(adminToken);
        setUnresolved(unresolvedData.unresolved);
      }
    } catch (error) {
      console.error('Error loading admin data:', error);
      if (error.response?.status === 401) {
        onLogout();
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async () => {
    if (!uploadFile) return;

    setIsLoading(true);
    setUploadStatus('Uploading...');

    try {
      const result = await adminAPI.uploadCSV(uploadFile, adminToken);
      setUploadStatus(`✅ ${result.message}`);
      setUploadFile(null);
      // Refresh data after upload
      setTimeout(() => loadData(), 1000);
    } catch (error) {
      console.error('Upload error:', error);
      setUploadStatus(`❌ Upload failed: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleReindex = async () => {
    if (!confirm('Are you sure you want to reindex the FAQ database?')) return;

    setIsLoading(true);
    try {
      const result = await adminAPI.reindex(adminToken);
      alert(`✅ ${result.message}`);
    } catch (error) {
      console.error('Reindex error:', error);
      alert(`❌ Reindex failed: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString();
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600 bg-green-50';
    if (confidence >= 0.5) return 'text-yellow-600 bg-yellow-50';
    return 'text-red-600 bg-red-50';
  };

  const tabs = [
    { id: 'overview', label: 'Overview', icon: BarChart3 },
    { id: 'logs', label: 'Recent Logs', icon: MessageSquareText },
    { id: 'unresolved', label: 'Unresolved', icon: AlertTriangle },
    { id: 'upload', label: 'Upload CSV', icon: Upload },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Admin Header */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
            <button
              onClick={onLogout}
              className="flex items-center space-x-2 px-4 py-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4" />
              <span>Logout</span>
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Navigation Tabs */}
        <div className="flex space-x-1 mb-8 bg-white p-1 rounded-lg border">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-2 rounded-md transition-colors ${
                activeTab === tab.id
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="flex items-center justify-center py-12">
            <div className="text-center">
              <RefreshCw className="w-8 h-8 animate-spin text-blue-600 mx-auto mb-2" />
              <p className="text-gray-600">Loading...</p>
            </div>
          </div>
        )}

        {/* Overview Tab */}
        {activeTab === 'overview' && summary && !isLoading && (
          <div className="space-y-6">
            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <div className="bg-white p-6 rounded-lg border">
                <div className="flex items-center">
                  <MessageSquareText className="w-8 h-8 text-blue-600" />
                  <div className="ml-4">
                    <p className="text-sm text-gray-600">Total Queries</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {summary.total_queries}
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-white p-6 rounded-lg border">
                <div className="flex items-center">
                  <Users className="w-8 h-8 text-green-600" />
                  <div className="ml-4">
                    <p className="text-sm text-gray-600">Total Sessions</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {summary.total_sessions}
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-white p-6 rounded-lg border">
                <div className="flex items-center">
                  <AlertTriangle className="w-8 h-8 text-red-600" />
                  <div className="ml-4">
                    <p className="text-sm text-gray-600">Unresolved</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {summary.unresolved_count}
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-white p-6 rounded-lg border">
                <div className="flex items-center">
                  <TrendingUp className="w-8 h-8 text-yellow-600" />
                  <div className="ml-4">
                    <p className="text-sm text-gray-600">Avg Confidence</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {Math.round(summary.avg_confidence * 100)}%
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Language Distribution */}
              <div className="bg-white p-6 rounded-lg border">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Language Distribution
                </h3>
                <div className="space-y-3">
                  {Object.entries(summary.language_distribution).map(([lang, count]) => (
                    <div key={lang} className="flex items-center justify-between">
                      <span className="text-sm text-gray-600 uppercase">{lang}</span>
                      <div className="flex items-center space-x-2">
                        <div className="w-32 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{
                              width: `${(count / Math.max(...Object.values(summary.language_distribution))) * 100}%`
                            }}
                          />
                        </div>
                        <span className="text-sm font-medium text-gray-900 w-8">
                          {count}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Intent Distribution */}
              <div className="bg-white p-6 rounded-lg border">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Popular Topics
                </h3>
                <div className="space-y-3">
                  {Object.entries(summary.intent_distribution).slice(0, 8).map(([intent, count]) => (
                    <div key={intent} className="flex items-center justify-between">
                      <span className="text-sm text-gray-600 truncate">{intent}</span>
                      <div className="flex items-center space-x-2">
                        <div className="w-24 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-green-600 h-2 rounded-full"
                            style={{
                              width: `${(count / Math.max(...Object.values(summary.intent_distribution))) * 100}%`
                            }}
                          />
                        </div>
                        <span className="text-sm font-medium text-gray-900 w-8">
                          {count}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Recent Activity */}
            <div className="bg-white rounded-lg border">
              <div className="p-6 border-b">
                <h3 className="text-lg font-semibold text-gray-900">Recent Activity</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Session
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        User Query
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Response
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Confidence
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Time
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {summary.recent_activity.map((activity, index) => (
                      <tr key={index}>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                          {activity.session_id.split('_')[1]}
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-900 max-w-xs truncate">
                          {activity.user_text}
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-900 max-w-xs truncate">
                          {activity.reply_text}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getConfidenceColor(activity.confidence)}`}>
                            {Math.round(activity.confidence * 100)}%
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {formatTimestamp(activity.timestamp)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Logs Tab */}
        {activeTab === 'logs' && !isLoading && (
          <div className="bg-white rounded-lg border">
            <div className="p-6 border-b flex items-center justify-between">
              <h3 className="text-lg font-semibold text-gray-900">Recent Conversation Logs</h3>
              <button
                onClick={loadData}
                className="flex items-center space-x-2 px-3 py-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
              >
                <RefreshCw className="w-4 h-4" />
                <span>Refresh</span>
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      ID
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Session
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      User Text
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Lang
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Reply
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Source
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Confidence
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Timestamp
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {logs.map((log) => (
                    <tr key={log.id}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                        {log.id}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                        {log.session_id.split('_')[1]}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-900 max-w-xs truncate">
                        {log.user_text}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 uppercase">
                        {log.detected_lang}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-900 max-w-xs truncate">
                        {log.reply_text}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500 max-w-xs truncate">
                        {log.source}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getConfidenceColor(log.confidence)}`}>
                          {Math.round(log.confidence * 100)}%
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {formatTimestamp(log.timestamp)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Unresolved Tab */}
        {activeTab === 'unresolved' && !isLoading && (
          <div className="bg-white rounded-lg border">
            <div className="p-6 border-b">
              <h3 className="text-lg font-semibold text-gray-900">
                Unresolved Queries (Low Confidence Responses)
              </h3>
              <p className="text-sm text-gray-600 mt-1">
                These queries received responses with confidence below 35%. Consider adding them to the FAQ database.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-red-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Session
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      User Query
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      System Response
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Confidence
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Timestamp
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {unresolved.map((query, index) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                        {query.session_id.split('_')[1]}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-900 max-w-md">
                        <div className="font-medium">{query.user_text}</div>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-600 max-w-md">
                        {query.reply_text}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full text-red-600 bg-red-50">
                          {Math.round(query.confidence * 100)}%
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {formatTimestamp(query.timestamp)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {unresolved.length === 0 && (
                <div className="p-12 text-center text-gray-500">
                  <CheckCircle className="w-12 h-12 mx-auto mb-4 text-green-600" />
                  <p>No unresolved queries found. Great job!</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Upload Tab */}
        {activeTab === 'upload' && (
          <div className="space-y-6">
            {/* Upload Section */}
            <div className="bg-white p-6 rounded-lg border">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                Upload FAQ CSV File
              </h3>
              <div className="space-y-4">
                <div>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                    className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                  />
                </div>
                
                <div className="flex items-center space-x-4">
                  <button
                    onClick={handleFileUpload}
                    disabled={!uploadFile || isLoading}
                    className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    <Upload className="w-4 h-4" />
                    <span>Upload & Reindex</span>
                  </button>
                  
                  <button
                    onClick={handleReindex}
                    disabled={isLoading}
                    className="flex items-center space-x-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    <Database className="w-4 h-4" />
                    <span>Reindex Only</span>
                  </button>
                </div>
                
                {uploadStatus && (
                  <div className="p-3 bg-gray-50 rounded-lg">
                    <p className="text-sm">{uploadStatus}</p>
                  </div>
                )}
              </div>
            </div>

            {/* CSV Format Guide */}
            <div className="bg-white p-6 rounded-lg border">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                CSV Format Requirements
              </h3>
              <div className="space-y-3 text-sm text-gray-600">
                <p><strong>Required columns:</strong></p>
                <ul className="list-disc list-inside ml-4 space-y-1">
                  <li><code>id</code> - Unique identifier</li>
                  <li><code>intent</code> - Category/topic of the question</li>
                  <li><code>question</code> - The actual question</li>
                  <li><code>answer_en</code> - Answer in English (required)</li>
                  <li><code>source</code> - Source of information (e.g., "Academic Office")</li>
                </ul>
                
                <p><strong>Optional multilingual columns:</strong></p>
                <ul className="list-disc list-inside ml-4 space-y-1">
                  <li><code>answer_hi</code> - Answer in Hindi</li>
                  <li><code>answer_gu</code> - Answer in Gujarati</li>
                  <li><code>answer_mr</code> - Answer in Marathi</li>
                  <li><code>answer_pa</code> - Answer in Punjabi</li>
                  <li><code>tags</code> - Comma-separated keywords</li>
                </ul>
                
                <div className="mt-4 p-3 bg-yellow-50 rounded-lg">
                  <p className="text-yellow-800 text-sm">
                    ⚠️ <strong>Warning:</strong> Uploading a new CSV file will replace all existing FAQ data. 
                    Make sure to backup your current data before uploading.
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AdminPanel;