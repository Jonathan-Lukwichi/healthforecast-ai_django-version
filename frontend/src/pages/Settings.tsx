import React, { useState } from 'react';
import { toast } from 'react-toastify';
import { UserCircleIcon, KeyIcon } from '@heroicons/react/24/outline';
import { useAuth } from '../context/AuthContext';

export default function Settings() {
  const { user } = useAuth();
  const [isChangingPassword, setIsChangingPassword] = useState(false);

  return (
    <div className="space-y-8 animate-fadeIn max-w-3xl">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-white">Settings</h1>
        <p className="text-slate-400 mt-1">Manage your account</p>
      </div>

      {/* Profile Section */}
      <div className="glass-card p-6">
        <div className="flex items-center mb-6">
          <UserCircleIcon className="w-6 h-6 text-blue-400 mr-2" />
          <h3 className="text-lg font-semibold text-white">Profile</h3>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-400">
                Username
              </label>
              <p className="text-white mt-1">{user?.username}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-400">
                Email
              </label>
              <p className="text-white mt-1">{user?.email}</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-400">
                First Name
              </label>
              <p className="text-white mt-1">{user?.first_name || '--'}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-400">
                Last Name
              </label>
              <p className="text-white mt-1">{user?.last_name || '--'}</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-400">
                Organization
              </label>
              <p className="text-white mt-1">{user?.organization || '--'}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-400">
                Role
              </label>
              <span className={`badge mt-1 ${user?.role === 'admin' ? 'badge-success' : 'badge-info'}`}>
                {user?.role?.toUpperCase()}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Security Section */}
      <div className="glass-card p-6">
        <div className="flex items-center mb-6">
          <KeyIcon className="w-6 h-6 text-blue-400 mr-2" />
          <h3 className="text-lg font-semibold text-white">Security</h3>
        </div>

        <button
          onClick={() => setIsChangingPassword(!isChangingPassword)}
          className="btn-secondary"
        >
          Change Password
        </button>

        {isChangingPassword && (
          <form className="mt-6 space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Current Password
              </label>
              <input
                type="password"
                className="input-field"
                placeholder="Enter current password"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                New Password
              </label>
              <input
                type="password"
                className="input-field"
                placeholder="Enter new password"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Confirm New Password
              </label>
              <input
                type="password"
                className="input-field"
                placeholder="Confirm new password"
              />
            </div>
            <div className="flex space-x-3">
              <button
                type="button"
                onClick={() => toast.info('Password change not implemented')}
                className="btn-primary"
              >
                Update Password
              </button>
              <button
                type="button"
                onClick={() => setIsChangingPassword(false)}
                className="btn-secondary"
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </div>

      {/* App Info */}
      <div className="glass-card p-6">
        <h3 className="text-lg font-semibold text-white mb-4">About</h3>
        <div className="space-y-2 text-sm text-slate-400">
          <p>HealthForecast AI v1.0.0</p>
          <p>Enterprise Healthcare Intelligence Platform</p>
          <p className="text-slate-500 mt-4">
            Built with Django, React, and Machine Learning
          </p>
        </div>
      </div>
    </div>
  );
}
