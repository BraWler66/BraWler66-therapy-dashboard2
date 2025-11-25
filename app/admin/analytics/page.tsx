'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { apiClient, API_ENDPOINTS } from '@/lib/api';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/Card';
import toast, { Toaster } from 'react-hot-toast';
import { ArrowLeft, Activity as ActivityIcon, TrendingUp } from 'lucide-react';
import { ActivityLog } from '@/lib/types';
import { formatDate } from '@/lib/utils';

export default function AdminAnalyticsPage() {
  const router = useRouter();
  const [activities, setActivities] = useState<ActivityLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchActivities();
  }, []);

  const fetchActivities = async () => {
    try {
      const response = await apiClient.get(API_ENDPOINTS.ADMIN_ACTIVITY, {
        params: { limit: 100 },
      });
      setActivities(response.data);
    } catch (error) {
      toast.error('Failed to load activity logs');
    } finally {
      setLoading(false);
    }
  };

  const getActivityColor = (type: string) => {
    switch (type) {
      case 'login':
        return 'bg-blue-500/20 text-blue-400';
      case 'session_created':
        return 'bg-green-500/20 text-green-400';
      case 'report_generated':
        return 'bg-purple-500/20 text-purple-400';
      case 'report_downloaded':
        return 'bg-yellow-500/20 text-yellow-400';
      case 'user_created':
        return 'bg-cyan-500/20 text-cyan-400';
      default:
        return 'bg-gray-500/20 text-gray-400';
    }
  };

  return (
    <div className="min-h-screen bg-black text-white">
      <Toaster position="top-right" />

      <header className="bg-gray-900/50 backdrop-blur-xl border-b border-gray-800 px-8 py-6">
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            onClick={() => router.push('/admin/dashboard')}
            className="text-gray-400 hover:text-white"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">Analytics & Activity</h1>
            <p className="text-gray-400 mt-1">Monitor platform usage and user activity</p>
          </div>
        </div>
      </header>

      <div className="px-8 py-6">
        <Card className="border-gray-800 bg-gray-900/50 mb-6">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <TrendingUp className="w-6 h-6" />
              Recent Activity
            </CardTitle>
            <CardDescription className="text-gray-400">
              Real-time activity feed across all users
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center text-gray-400 py-12">Loading activities...</div>
            ) : activities.length === 0 ? (
              <div className="text-center text-gray-400 py-12">
                <ActivityIcon className="w-16 h-16 mx-auto mb-4 text-gray-600" />
                <p>No activity recorded yet</p>
              </div>
            ) : (
              <div className="space-y-4">
                {activities.map((activity) => (
                  <div
                    key={activity.activity_id}
                    className="flex items-start gap-4 p-4 bg-gray-800/50 rounded-lg hover:bg-gray-800 transition-colors"
                  >
                    <div
                      className={`px-3 py-1 rounded-full text-xs font-medium ${getActivityColor(
                        activity.activity_type
                      )}`}
                    >
                      {activity.activity_type.replace('_', ' ')}
                    </div>
                    <div className="flex-1">
                      <p className="text-white font-medium">{activity.user_name}</p>
                      <p className="text-gray-400 text-sm mt-1">{activity.description}</p>
                      <p className="text-gray-500 text-xs mt-2">{formatDate(activity.timestamp)}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Activity Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <Card className="border-gray-800 bg-gray-900/50">
            <CardContent className="p-6">
              <p className="text-sm text-gray-400 mb-2">Total Logins</p>
              <p className="text-3xl font-bold text-white">
                {activities.filter((a) => a.activity_type === 'login').length}
              </p>
            </CardContent>
          </Card>

          <Card className="border-gray-800 bg-gray-900/50">
            <CardContent className="p-6">
              <p className="text-sm text-gray-400 mb-2">Sessions Created</p>
              <p className="text-3xl font-bold text-white">
                {activities.filter((a) => a.activity_type === 'session_created').length}
              </p>
            </CardContent>
          </Card>

          <Card className="border-gray-800 bg-gray-900/50">
            <CardContent className="p-6">
              <p className="text-sm text-gray-400 mb-2">Reports Generated</p>
              <p className="text-3xl font-bold text-white">
                {activities.filter((a) => a.activity_type === 'report_generated').length}
              </p>
            </CardContent>
          </Card>

          <Card className="border-gray-800 bg-gray-900/50">
            <CardContent className="p-6">
              <p className="text-sm text-gray-400 mb-2">Downloads</p>
              <p className="text-3xl font-bold text-white">
                {activities.filter((a) => a.activity_type === 'report_downloaded').length}
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
