import React from 'react';
import { Bot, User, ExternalLink, AlertCircle, CheckCircle } from 'lucide-react';

interface MessageProps {
  message: string;
  isBot: boolean;
  timestamp: Date;
  source?: string;
  confidence?: number;
}

const Message: React.FC<MessageProps> = ({ 
  message, 
  isBot, 
  timestamp, 
  source, 
  confidence 
}) => {
  const formatTime = (date: Date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const getConfidenceColor = (conf: number) => {
    if (conf >= 0.8) return 'text-green-600';
    if (conf >= 0.5) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getConfidenceIcon = (conf: number) => {
    if (conf >= 0.8) return <CheckCircle className="w-3 h-3" />;
    if (conf >= 0.5) return <AlertCircle className="w-3 h-3" />;
    return <AlertCircle className="w-3 h-3" />;
  };

  const formatConfidence = (conf: number) => {
    return `${Math.round(conf * 100)}%`;
  };

  return (
    <div className={`flex items-start space-x-3 ${isBot ? '' : 'flex-row-reverse space-x-reverse'}`}>
      {/* Avatar */}
      <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
        isBot ? 'bg-blue-100' : 'bg-gray-100'
      }`}>
        {isBot ? (
          <Bot className="w-4 h-4 text-blue-600" />
        ) : (
          <User className="w-4 h-4 text-gray-600" />
        )}
      </div>

      {/* Message Bubble */}
      <div className={`flex flex-col max-w-[75%] ${isBot ? 'items-start' : 'items-end'}`}>
        <div className={`px-4 py-2 rounded-lg ${
          isBot 
            ? 'bg-gray-100 text-gray-800' 
            : 'bg-blue-600 text-white'
        }`}>
          <p className="text-sm whitespace-pre-wrap break-words">
            {message}
          </p>
        </div>

        {/* Metadata */}
        <div className={`mt-1 flex items-center space-x-2 text-xs text-gray-500 ${
          isBot ? 'flex-row' : 'flex-row-reverse space-x-reverse'
        }`}>
          <span>{formatTime(timestamp)}</span>
          
          {/* Source Citation for Bot Messages */}
          {isBot && source && source !== 'System' && source !== 'Error Handler' && (
            <div className="flex items-center space-x-1">
              <ExternalLink className="w-3 h-3" />
              <span className="font-medium">Source: {source}</span>
            </div>
          )}
        </div>

        {/* Confidence Score for Bot Messages */}
        {isBot && typeof confidence === 'number' && confidence > 0 && (
          <div className={`mt-1 flex items-center space-x-1 text-xs ${getConfidenceColor(confidence)}`}>
            {getConfidenceIcon(confidence)}
            <span>
              Confidence: {formatConfidence(confidence)}
            </span>
          </div>
        )}

        {/* Low Confidence Warning */}
        {isBot && typeof confidence === 'number' && confidence < 0.35 && (
          <div className="mt-1 text-xs text-orange-600 bg-orange-50 px-2 py-1 rounded">
            ⚠️ This answer may not be accurate. Please verify with the office.
          </div>
        )}

        {/* Fallback Message Indicator */}
        {isBot && source === 'Fallback System' && (
          <div className="mt-1 text-xs text-blue-600 bg-blue-50 px-2 py-1 rounded">
            💡 Try asking about: fees, scholarships, hostel, certificates, or timetable
          </div>
        )}

        {/* Error Message Indicator */}
        {isBot && source === 'Error Handler' && (
          <div className="mt-1 text-xs text-red-600 bg-red-50 px-2 py-1 rounded">
            🚨 Technical issue occurred. Please try again later.
          </div>
        )}
      </div>
    </div>
  );
};

export default Message;