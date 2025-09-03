import React, { useState, useEffect } from 'react';
import ChatWidget from './components/ChatWidget';
import AdminPanel from './components/AdminPanel';
import { Shield, MessageSquare } from 'lucide-react';
import './styles.css';

const App: React.FC = () => {
  const [isAdminMode, setIsAdminMode] = useState(false);
  const [adminToken, setAdminToken] = useState('');
  const [isAdminAuthenticated, setIsAdminAuthenticated] = useState(false);

  useEffect(() => {
    // Check if admin token is stored
    const storedToken = localStorage.getItem('admin_token');
    if (storedToken) {
      setAdminToken(storedToken);
      setIsAdminAuthenticated(true);
    }
  }, []);

  const handleAdminLogin = (token: string) => {
    setAdminToken(token);
    setIsAdminAuthenticated(true);
    localStorage.setItem('admin_token', token);
  };

  const handleAdminLogout = () => {
    setAdminToken('');
    setIsAdminAuthenticated(false);
    setIsAdminMode(false);
    localStorage.removeItem('admin_token');
  };

  const toggleAdminMode = () => {
    if (isAdminAuthenticated) {
      setIsAdminMode(!isAdminMode);
    } else {
      const token = prompt('Enter admin token:');
      if (token) {
        // In production, verify token with backend
        handleAdminLogin(token);
        setIsAdminMode(true);
      }
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center">
                <MessageSquare className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">
                  Campus Assistant
                </h1>
                <p className="text-sm text-gray-600">
                  Multilingual FAQ Support
                </p>
              </div>
            </div>
            
            <button
              onClick={toggleAdminMode}
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                isAdminMode
                  ? 'bg-red-100 text-red-700 hover:bg-red-200'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
              title={isAdminMode ? 'Exit Admin Mode' : 'Enter Admin Mode'}
            >
              <Shield className="w-4 h-4" />
              <span className="text-sm font-medium">
                {isAdminMode ? 'Exit Admin' : 'Admin'}
              </span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative">
        {isAdminMode ? (
          <AdminPanel 
            adminToken={adminToken} 
            onLogout={handleAdminLogout}
          />
        ) : (
          <>
            {/* Welcome Section */}
            <div className="max-w-4xl mx-auto px-4 py-16 text-center">
              <h2 className="text-4xl font-bold text-gray-900 mb-6">
                Welcome to Campus Assistant
              </h2>
              <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
                Get instant answers to your questions about fees, scholarships, 
                hostel, certificates, and more. Available in multiple languages.
              </p>
              
              {/* Language Support Badges */}
              <div className="flex flex-wrap justify-center gap-3 mb-12">
                {[
                  { code: 'EN', name: 'English' },
                  { code: 'हिं', name: 'Hindi' },
                  { code: 'ગુ', name: 'Gujarati' },
                  { code: 'मर', name: 'Marathi' },
                  { code: 'ਪੰ', name: 'Punjabi' }
                ].map((lang) => (
                  <span
                    key={lang.code}
                    className="inline-flex items-center px-3 py-1 rounded-full text-sm bg-blue-100 text-blue-800"
                  >
                    <span className="font-medium mr-1">{lang.code}</span>
                    {lang.name}
                  </span>
                ))}
              </div>

              {/* Sample Questions */}
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6 mb-16">
                <div className="bg-white p-6 rounded-xl shadow-sm border hover:shadow-md transition-shadow">
                  <h3 className="font-semibold text-gray-900 mb-3">💰 Fees</h3>
                  <p className="text-gray-600 text-sm">
                    "What is the fee structure?"<br/>
                    "fees ki last date kab hai?"
                  </p>
                </div>
                
                <div className="bg-white p-6 rounded-xl shadow-sm border hover:shadow-md transition-shadow">
                  <h3 className="font-semibold text-gray-900 mb-3">🎓 Scholarships</h3>
                  <p className="text-gray-600 text-sm">
                    "What scholarships are available?"<br/>
                    "scholarship ke liye kya karna hai?"
                  </p>
                </div>
                
                <div className="bg-white p-6 rounded-xl shadow-sm border hover:shadow-md transition-shadow">
                  <h3 className="font-semibold text-gray-900 mb-3">🏠 Hostel</h3>
                  <p className="text-gray-600 text-sm">
                    "How to apply for hostel?"<br/>
                    "hostel ke charges kitne hain?"
                  </p>
                </div>
              </div>

              {/* Chat Widget Instructions */}
              <div className="text-center">
                <p className="text-gray-600 mb-4">
                  Click the chat button below to start asking questions
                </p>
                <div className="animate-bounce">
                  <div className="w-12 h-12 bg-blue-600 rounded-full mx-auto flex items-center justify-center">
                    <MessageSquare className="w-6 h-6 text-white" />
                  </div>
                </div>
              </div>
            </div>

            {/* Chat Widget */}
            <ChatWidget />
          </>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-16">
        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="text-center text-gray-600">
            <p className="mb-2">
              Campus Assistant - Multilingual FAQ Support
            </p>
            <p className="text-sm">
              For technical issues, contact: 
              <a href="mailto:support@college.edu" className="text-blue-600 hover:underline ml-1">
                support@college.edu
              </a>
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default App;