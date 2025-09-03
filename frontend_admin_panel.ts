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
        const unresolvedData = await adminAPI.get