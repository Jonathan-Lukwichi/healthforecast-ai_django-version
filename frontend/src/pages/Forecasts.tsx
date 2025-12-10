import React, { useState, useEffect } from 'react';
import { toast } from 'react-toastify';
import {
  CalendarDaysIcon,
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  MinusIcon,
} from '@heroicons/react/24/outline';
import api from '../services/api';
import { ForecastCard, Forecast } from '../types';

export default function Forecasts() {
  const [forecastCards, setForecastCards] = useState<ForecastCard[]>([]);
  const [forecasts, setForecasts] = useState<Forecast[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadForecasts();
  }, []);

  const loadForecasts = async () => {
    try {
      const [cardsData, historyData] = await Promise.all([
        api.getForecastCards(),
        api.getLatestForecasts(),
      ]);
      setForecastCards(cardsData);
      setForecasts(historyData);
    } catch (error) {
      console.error('Failed to load forecasts:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'up':
        return <ArrowTrendingUpIcon className="w-6 h-6 text-green-400" />;
      case 'down':
        return <ArrowTrendingDownIcon className="w-6 h-6 text-red-400" />;
      default:
        return <MinusIcon className="w-6 h-6 text-slate-400" />;
    }
  };

  const getTrendColor = (trend: string) => {
    switch (trend) {
      case 'up':
        return 'border-green-500/30 bg-green-500/5';
      case 'down':
        return 'border-red-500/30 bg-red-500/5';
      default:
        return 'border-slate-600/50';
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="spinner w-12 h-12"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-white">Forecasts</h1>
        <p className="text-slate-400 mt-1">7-day patient arrival predictions</p>
      </div>

      {/* Forecast Cards */}
      {forecastCards.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-4">
          {forecastCards.map((card, index) => (
            <div
              key={index}
              className={`glass-card p-5 border ${getTrendColor(card.trend)}`}
            >
              <div className="flex items-center justify-between mb-3">
                <div>
                  <p className="text-lg font-semibold text-white">{card.day_name}</p>
                  <p className="text-xs text-slate-400">
                    {new Date(card.date).toLocaleDateString('en-US', {
                      month: 'short',
                      day: 'numeric',
                    })}
                  </p>
                </div>
                {getTrendIcon(card.trend)}
              </div>

              <p className="text-3xl font-bold text-white mb-2">
                {card.predicted_arrivals}
              </p>

              {card.confidence.lower && card.confidence.upper && (
                <p className="text-xs text-slate-400">
                  CI: {Math.round(card.confidence.lower)} -{' '}
                  {Math.round(card.confidence.upper)}
                </p>
              )}

              <div className="mt-3 pt-3 border-t border-slate-700/50">
                <p className="text-xs text-slate-400">Horizon: H+{card.horizon}</p>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="glass-card p-12 text-center">
          <CalendarDaysIcon className="w-16 h-16 text-slate-600 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-white mb-2">No forecasts available</h3>
          <p className="text-slate-400">
            Train a model and generate forecasts to see predictions
          </p>
        </div>
      )}

      {/* Category Breakdown */}
      {forecastCards.length > 0 && forecastCards[0]?.category_breakdown && (
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            Category Breakdown (Tomorrow)
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
            {Object.entries(forecastCards[0].category_breakdown || {}).map(
              ([category, count]) => (
                <div
                  key={category}
                  className="p-4 bg-slate-700/30 rounded-lg text-center"
                >
                  <p className="text-sm text-slate-400">{category}</p>
                  <p className="text-2xl font-bold text-white mt-1">{count}</p>
                </div>
              )
            )}
          </div>
        </div>
      )}

      {/* Recent Forecasts Table */}
      {forecasts.length > 0 && (
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Recent Forecasts</h3>
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Forecast Date</th>
                  <th>Horizon</th>
                  <th>Predicted</th>
                  <th>Confidence Interval</th>
                  <th>Model</th>
                  <th>Generated</th>
                </tr>
              </thead>
              <tbody>
                {forecasts.map((forecast) => (
                  <tr key={forecast.id}>
                    <td className="font-medium text-white">
                      {new Date(forecast.forecast_date).toLocaleDateString()}
                    </td>
                    <td>H+{forecast.horizon}</td>
                    <td className="text-lg font-semibold text-blue-400">
                      {forecast.total_arrivals_rounded}
                    </td>
                    <td>
                      {forecast.confidence_lower && forecast.confidence_upper
                        ? `${Math.round(forecast.confidence_lower)} - ${Math.round(
                            forecast.confidence_upper
                          )}`
                        : '--'}
                    </td>
                    <td>
                      <span className="badge badge-info">
                        {forecast.model_type?.toUpperCase()}
                      </span>
                    </td>
                    <td className="text-slate-400">
                      {new Date(forecast.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
