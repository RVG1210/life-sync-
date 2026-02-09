import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  FlatList,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { createTask, getTasks, getCallLogs } from '../services/api';

interface Task {
  id: number;
  action: string;
  status: string;
  created_at: string;
}

interface CallLog {
  id: number;
  caller_number: string;
  call_type: string;
  purpose: string;
  timestamp: string;
}

export default function DashboardScreen() {
  const [morningPlan, setMorningPlan] = useState('');
  const [tasks, setTasks] = useState<Task[]>([]);
  const [callLogs, setCallLogs] = useState<CallLog[]>([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    loadData();
    // Refresh data every 30 seconds
    const interval = setInterval(loadData, 30000);
    return () => clearInterval(interval);
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [tasksData, logsData] = await Promise.all([
        getTasks(),
        getCallLogs(),
      ]);
      setTasks(tasksData || []);
      setCallLogs(logsData || []);
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitPlan = async () => {
    if (!morningPlan.trim()) {
      Alert.alert('Validation', 'Please enter your morning plan.');
      return;
    }

    try {
      setSubmitting(true);
      await createTask(morningPlan.trim());
      Alert.alert('Success', 'Morning plan submitted! Your AI assistant will execute it.');
      setMorningPlan('');
      loadData();
    } catch (error) {
      Alert.alert('Error', 'Failed to submit plan. Please try again.');
      console.error(error);
    } finally {
      setSubmitting(false);
    }
  };

  const formatTime = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return timestamp;
    }
  };

  const formatDate = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      const today = new Date();
      const yesterday = new Date(today);
      yesterday.setDate(yesterday.getDate() - 1);

      if (date.toDateString() === today.toDateString()) {
        return 'Today';
      } else if (date.toDateString() === yesterday.toDateString()) {
        return 'Yesterday';
      } else {
        return date.toLocaleDateString('en-IN', {
          day: 'numeric',
          month: 'short',
        });
      }
    } catch {
      return '';
    }
  };

  const getCallPurposeDisplay = (log: CallLog) => {
    if (log.purpose === 'delivery') {
      return 'Delivery Driver';
    } else if (log.purpose === 'task_execution') {
      return 'Task Execution';
    } else {
      return 'Unknown Caller';
    }
  };

  const getCallStatusDisplay = (log: CallLog) => {
    if (log.purpose === 'delivery' && log.status === 'handled') {
      return 'Guided Successfully';
    }
    return log.status.charAt(0).toUpperCase() + log.status.slice(1);
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.content}>
        {/* Morning Plan Section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>📋 Morning Plan</Text>
          <Text style={styles.sectionDescription}>
            Dictate your daily plan and let the AI execute it for you.
          </Text>
          <TextInput
            style={styles.planInput}
            placeholder="e.g., Book a table for 2 at 7 PM at Olive Garden..."
            placeholderTextColor="#999"
            multiline
            numberOfLines={4}
            value={morningPlan}
            onChangeText={setMorningPlan}
            textAlignVertical="top"
          />
          <TouchableOpacity
            style={[styles.submitButton, submitting && styles.submitButtonDisabled]}
            onPress={handleSubmitPlan}
            disabled={submitting}
          >
            {submitting ? (
              <ActivityIndicator size="small" color="#fff" />
            ) : (
              <Text style={styles.submitButtonText}>Submit Plan</Text>
            )}
          </TouchableOpacity>
        </View>

        {/* Recent Tasks */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>✅ Recent Tasks</Text>
          {loading && tasks.length === 0 ? (
            <ActivityIndicator size="small" color="#007AFF" style={styles.loader} />
          ) : tasks.length === 0 ? (
            <Text style={styles.emptyText}>No tasks yet. Submit your morning plan to get started!</Text>
          ) : (
            <View style={styles.taskList}>
              {tasks.slice(0, 5).map((task) => (
                <View key={task.id} style={styles.taskItem}>
                  <Text style={styles.taskAction}>{task.action}</Text>
                  <View style={styles.taskMeta}>
                    <Text style={[styles.taskStatus, styles[`status${task.status}`]]}>
                      {task.status}
                    </Text>
                    <Text style={styles.taskTime}>
                      {formatTime(task.created_at)}
                    </Text>
                  </View>
                </View>
              ))}
            </View>
          )}
        </View>

        {/* Recent Calls */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>📞 Recent Calls</Text>
          {loading && callLogs.length === 0 ? (
            <ActivityIndicator size="small" color="#007AFF" style={styles.loader} />
          ) : callLogs.length === 0 ? (
            <Text style={styles.emptyText}>No call logs yet.</Text>
          ) : (
            <View style={styles.callLogList}>
              {callLogs.slice(0, 10).map((log) => (
                <View key={log.id} style={styles.callLogItem}>
                  <View style={styles.callLogHeader}>
                    <Text style={styles.callLogPurpose}>
                      {getCallPurposeDisplay(log)}
                    </Text>
                    <Text style={styles.callLogType}>
                      {log.call_type === 'inbound' ? '📥 Inbound' : '📤 Outbound'}
                    </Text>
                  </View>
                  <Text style={styles.callLogStatus}>
                    {getCallStatusDisplay(log)} • {formatTime(log.timestamp)}
                  </Text>
                  {log.purpose === 'delivery' && (
                    <Text style={styles.callLogNote}>
                      ✓ Address guide provided via voice and SMS
                    </Text>
                  )}
                </View>
              ))}
            </View>
          )}
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  content: {
    padding: 20,
  },
  section: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 8,
  },
  sectionDescription: {
    fontSize: 14,
    color: '#666',
    marginBottom: 16,
    lineHeight: 20,
  },
  planInput: {
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    color: '#333',
    borderWidth: 1,
    borderColor: '#ddd',
    minHeight: 100,
    marginBottom: 12,
    textAlignVertical: 'top',
  },
  submitButton: {
    backgroundColor: '#007AFF',
    borderRadius: 8,
    padding: 14,
    alignItems: 'center',
    justifyContent: 'center',
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  loader: {
    padding: 20,
  },
  emptyText: {
    color: '#999',
    fontStyle: 'italic',
    textAlign: 'center',
    padding: 20,
  },
  taskList: {
    gap: 12,
  },
  taskItem: {
    padding: 12,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    borderLeftWidth: 4,
    borderLeftColor: '#007AFF',
  },
  taskAction: {
    fontSize: 15,
    color: '#333',
    marginBottom: 8,
  },
  taskMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  taskStatus: {
    fontSize: 12,
    fontWeight: '600',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
  },
  statuspending: {
    backgroundColor: '#FFF3CD',
    color: '#856404',
  },
  statusin_progress: {
    backgroundColor: '#D1ECF1',
    color: '#0C5460',
  },
  statuscompleted: {
    backgroundColor: '#D4EDDA',
    color: '#155724',
  },
  statusfailed: {
    backgroundColor: '#F8D7DA',
    color: '#721C24',
  },
  taskTime: {
    fontSize: 12,
    color: '#666',
  },
  callLogList: {
    gap: 12,
  },
  callLogItem: {
    padding: 12,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    borderLeftWidth: 4,
    borderLeftColor: '#34C759',
  },
  callLogHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
  },
  callLogPurpose: {
    fontSize: 15,
    fontWeight: '600',
    color: '#333',
  },
  callLogType: {
    fontSize: 12,
    color: '#666',
  },
  callLogStatus: {
    fontSize: 13,
    color: '#666',
    marginBottom: 4,
  },
  callLogNote: {
    fontSize: 12,
    color: '#34C759',
    fontStyle: 'italic',
  },
});

