import React, { Fragment } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { Menu, Transition } from '@headlessui/react';
import {
  HomeIcon,
  CircleStackIcon,
  CubeIcon,
  ChartBarIcon,
  CalendarDaysIcon,
  ChartPieIcon,
  Cog6ToothIcon,
  ArrowRightOnRectangleIcon,
  UserCircleIcon,
  BeakerIcon,
  CloudIcon,
} from '@heroicons/react/24/outline';
import { useAuth } from '../context/AuthContext';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: HomeIcon },
  { name: 'Data Hub', href: '/data-hub', icon: CircleStackIcon, adminOnly: true },
  { name: 'Supabase', href: '/supabase', icon: CloudIcon, adminOnly: true },
  { name: 'Data Preparation', href: '/data-preparation', icon: BeakerIcon, adminOnly: true },
  { name: 'EDA', href: '/eda', icon: ChartPieIcon },
  { name: 'Modeling Hub', href: '/modeling-hub', icon: CubeIcon, adminOnly: true },
  { name: 'Forecasts', href: '/forecast', icon: CalendarDaysIcon },
  { name: 'Benchmarks', href: '/benchmarks', icon: ChartBarIcon },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const filteredNavigation = navigation.filter(
    (item) => !item.adminOnly || user?.role === 'admin'
  );

  return (
    <div className="min-h-screen bg-background-dark">
      {/* Background gradient orbs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="gradient-orb gradient-orb-1 animate-pulse-slow"></div>
        <div className="gradient-orb gradient-orb-2 animate-pulse-slow"></div>
      </div>

      {/* Sidebar */}
      <div className="fixed inset-y-0 left-0 w-64 glass-card border-r border-slate-700/50">
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center h-16 px-6 border-b border-slate-700/50">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-cyan-500 rounded-lg flex items-center justify-center">
                <ChartBarIcon className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-lg font-bold gradient-text">HealthForecast</h1>
                <p className="text-xs text-slate-400">AI Platform</p>
              </div>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {filteredNavigation.map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                className={({ isActive }) =>
                  `flex items-center px-3 py-2.5 text-sm font-medium rounded-lg transition-all duration-200 ${
                    isActive
                      ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                      : 'text-slate-300 hover:bg-slate-700/50 hover:text-white'
                  }`
                }
              >
                <item.icon className="w-5 h-5 mr-3" />
                {item.name}
              </NavLink>
            ))}
          </nav>

          {/* User section */}
          <div className="p-3 border-t border-slate-700/50">
            <Menu as="div" className="relative">
              <Menu.Button className="flex items-center w-full px-3 py-2.5 text-sm font-medium text-slate-300 rounded-lg hover:bg-slate-700/50 transition-all duration-200">
                <UserCircleIcon className="w-8 h-8 mr-3 text-slate-400" />
                <div className="flex-1 text-left">
                  <p className="font-medium text-white">{user?.username}</p>
                  <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
                </div>
              </Menu.Button>

              <Transition
                as={Fragment}
                enter="transition ease-out duration-100"
                enterFrom="transform opacity-0 scale-95"
                enterTo="transform opacity-100 scale-100"
                leave="transition ease-in duration-75"
                leaveFrom="transform opacity-100 scale-100"
                leaveTo="transform opacity-0 scale-95"
              >
                <Menu.Items className="absolute bottom-full left-0 right-0 mb-2 bg-slate-800 border border-slate-700 rounded-lg shadow-xl overflow-hidden">
                  <Menu.Item>
                    {({ active }) => (
                      <NavLink
                        to="/settings"
                        className={`flex items-center px-4 py-2.5 text-sm ${
                          active ? 'bg-slate-700' : ''
                        } text-slate-300`}
                      >
                        <Cog6ToothIcon className="w-5 h-5 mr-3" />
                        Settings
                      </NavLink>
                    )}
                  </Menu.Item>
                  <Menu.Item>
                    {({ active }) => (
                      <button
                        onClick={handleLogout}
                        className={`flex items-center w-full px-4 py-2.5 text-sm ${
                          active ? 'bg-slate-700' : ''
                        } text-red-400`}
                      >
                        <ArrowRightOnRectangleIcon className="w-5 h-5 mr-3" />
                        Logout
                      </button>
                    )}
                  </Menu.Item>
                </Menu.Items>
              </Transition>
            </Menu>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div className="pl-64">
        <main className="p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
