import React, { useState, useEffect } from 'react';
import {
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  MinusIcon,
  UserGroupIcon,
  CubeIcon,
  CircleStackIcon,
  ChartBarIcon,
} from '@heroicons/react/24/outline';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import api from '../services/api';
import { DashboardSummary, TrendData } from '../types';

const COLORS = ['#3b82f6', '#22d3ee', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'];

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [trends, setTrends] = useState<TrendData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      const [summaryData, trendsData] = await Promise.all([
        api.getDashboardSummary(),
        api.getDashboardTrends(30),
      ]);
      setSummary(summaryData);
      setTrends(trendsData);
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'up':
        return <ArrowTrendingUpIcon className="w-5 h-5 text-green-400" />;
      case 'down':
        return <ArrowTrendingDownIcon className="w-5 h-5 text-red-400" />;
      default:
        return <MinusIcon className="w-5 h-5 text-slate-400" />;
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="spinner w-12 h-12"></div>
      </div>
    );
  }

  const chartData = trends
    ? [...trends.historical, ...trends.forecasts].map((item) => ({
        date: new Date(item.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        value: item.value,
        type: item.type,
      }))
    : [];

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-white">Dashboard</h1>
        <p className="text-slate-400 mt-1">Healthcare forecasting overview</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="glass-card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-slate-400">Today's Forecast</p>
              <p className="text-3xl font-bold text-white mt-1">
                {summary?.today_forecast ?? '--'}
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
              <UserGroupIcon className="w-6 h-6 text-blue-400" />
            </div>
          </div>
          <div className="flex items-center mt-4 text-sm">
            {getTrendIcon(summary?.weekly_trend || 'stable')}
            <span className="ml-2 text-slate-400">Weekly trend</span>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-slate-400">Tomorrow's Forecast</p>
              <p className="text-3xl font-bold text-white mt-1">
                {summary?.tomorrow_forecast ?? '--'}
              </p>
            </div>
            <div className="w-12 h-12 bg-cyan-500/20 rounded-lg flex items-center justify-center">
              <ChartBarIcon className="w-6 h-6 text-cyan-400" />
            </div>
          </div>
          <div className="flex items-center mt-4 text-sm">
            <span className="text-slate-400">
              {summary?.production_model?.name || 'No model selected'}
            </span>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-slate-400">Model Accuracy (R²)</p>
              <p className="text-3xl font-bold text-white mt-1">
                {summary?.model_accuracy?.r2
                  ? `${(summary.model_accuracy.r2 * 100).toFixed(1)}%`
                  : '--'}
              </p>
            </div>
            <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
              <CubeIcon className="w-6 h-6 text-green-400" />
            </div>
          </div>
          <div className="flex items-center mt-4 text-sm">
            <span className="text-slate-400">
              MAPE: {summary?.model_accuracy?.mape?.toFixed(1) ?? '--'}%
            </span>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-slate-400">Datasets</p>
              <p className="text-3xl font-bold text-white mt-1">
                {summary?.counts?.datasets ?? 0}
              </p>
            </div>
            <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">
              <CircleStackIcon className="w-6 h-6 text-purple-400" />
            </div>
          </div>
          <div className="flex items-center mt-4 text-sm">
            <span className="text-slate-400">
              {summary?.counts?.trained_models ?? 0} trained models
            </span>
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Historical & Forecast Chart */}
        <div className="lg:col-span-2 glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            Patient Arrivals - Historical & Forecast
          </h3>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="date" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1e293b',
                    border: '1px solid #475569',
                    borderRadius: '8px',
                  }}
                  labelStyle={{ color: '#fff' }}
                />
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 7-Day Forecast Preview */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-4">7-Day Forecast</h3>
          <div className="space-y-3">
            {summary?.forecast_preview?.map((item, index) => (
              <div
                key={index}
                className="flex items-center justify-between p-3 bg-slate-700/30 rounded-lg"
              >
                <div>
                  <p className="text-white font-medium">{item.day}</p>
                  <p className="text-xs text-slate-400">{item.date}</p>
                </div>
                <p className="text-xl font-bold text-blue-400">{item.arrivals}</p>
              </div>
            ))}
            {(!summary?.forecast_preview || summary.forecast_preview.length === 0) && (
              <p className="text-slate-400 text-center py-8">
                No forecasts available
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Day of Week Averages */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            Average Arrivals by Day of Week
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trends?.day_of_week_averages || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="day" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1e293b',
                    border: '1px solid #475569',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="average" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Category Breakdown */}
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            Arrivals by Category
          </h3>
          <div className="h-64">
            {trends?.category_breakdown && trends.category_breakdown.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={trends.category_breakdown}
                    dataKey="count"
                    nameKey="category"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label={({ category, percent }) =>
                      `${category} ${(percent * 100).toFixed(0)}%`
                    }
                    labelLine={false}
                  >
                    {trends.category_breakdown.map((_, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={COLORS[index % COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1e293b',
                      border: '1px solid #475569',
                      borderRadius: '8px',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-full text-slate-400">
                No category data available
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
