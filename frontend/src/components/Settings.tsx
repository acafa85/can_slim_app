"use client";

import React, { useState, useEffect } from "react";
import { useToast } from "@/context/ToastContext";
import { useLanguage } from "@/context/LanguageContext";
import { useTheme } from "@/context/ThemeContext";
import { useCurrency, Currency } from "@/context/CurrencyContext";
import {
  Settings as SettingsIcon,
  Moon,
  Sun,
  Bell,
  Globe,
  Database,
  CheckCircle,
  Save,
  RefreshCw,
  Palette,
  Clock,
  Monitor,
} from "lucide-react";

type ThemeMode = "light" | "dark" | "system" | "mango";
type RefreshInterval = 15 | 30 | 60 | 120;

interface SettingsState {
  theme: ThemeMode;
  currency: Currency;
  refreshInterval: RefreshInterval;
  notifications: boolean;
  priceAlerts: boolean;
  earningsAlerts: boolean;
  newsAlerts: boolean;
  autoSavePortfolio: boolean;
  showDecimalPlaces: number;
  defaultView: string;
}

const DEFAULT_SETTINGS: SettingsState = {
  theme: "system",
  currency: "USD",
  refreshInterval: 30,
  notifications: true,
  priceAlerts: true,
  earningsAlerts: true,
  newsAlerts: false,
  autoSavePortfolio: true,
  showDecimalPlaces: 2,
  defaultView: "dashboard",
};

export function Settings() {
  const { t, setLanguage, language } = useLanguage();
  const { theme: currentTheme, setTheme } = useTheme();
  const { setCurrency } = useCurrency();
  const [settings, setSettings] = useState<SettingsState>(DEFAULT_SETTINGS);
  const [activeSection, setActiveSection] = useState("general");
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  const { showToast } = useToast();

  useEffect(() => {
    const saved = localStorage.getItem("mango_settings");
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        setSettings({ ...DEFAULT_SETTINGS, ...parsed });
      } catch {
        setSettings(DEFAULT_SETTINGS);
      }
    }
  }, []);

  const updateSetting = <K extends keyof SettingsState>(key: K, value: SettingsState[K]) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
    if (key === "theme") {
      setTheme(value as ThemeMode);
    }
    if (key === "currency") {
      setCurrency(value as Currency);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    setSaveSuccess(false);
    try {
      localStorage.setItem("mango_settings", JSON.stringify(settings));
      setSaveSuccess(true);
      showToast("success", t('settings_saved'));
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch {
      showToast("error", t('settings_error'));
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = () => {
    setSettings(DEFAULT_SETTINGS);
    setLanguage("es");
    setTheme("system");
    setCurrency("USD");
    localStorage.removeItem("mango_settings");
    showToast("info", t('settings_reset'));
  };

  const sections = [
    { key: "general", label: t('settings_general'), icon: <SettingsIcon size={16} /> },
    { key: "appearance", label: t('settings_appearance'), icon: <Palette size={16} /> },
    { key: "notifications", label: t('settings_notifications'), icon: <Bell size={16} /> },
    { key: "data", label: t('settings_data'), icon: <Database size={16} /> },
  ];

  return (
    <div className="p-6 max-w-[1200px] mx-auto space-y-6 animate-in fade-in duration-500 bg-mango-bg text-mango-primary">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-black tracking-tight flex items-center gap-3">
            <SettingsIcon className="text-mango-accent" size={28} />
            {t('settings')}
          </h1>
          <p className="text-mango-text-muted mt-1 font-medium">
            {t('settings_desc')}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleReset}
            className="border border-mango-border rounded-lg px-4 py-2 text-xs font-bold text-mango-text-muted hover:text-mango-error hover:border-mango-error transition-all flex items-center gap-2"
          >
            <RefreshCw size={14} /> {t('settings_reset')}
          </button>
          <button
            onClick={handleSave}
            disabled={isSaving}
            className={`rounded-lg px-4 py-2 text-xs font-bold flex items-center gap-2 transition-all ${
              saveSuccess
                ? "bg-mango-success text-[#2D1B06]"
                : "bg-mango-accent text-mango-primary hover:brightness-110"
            } disabled:opacity-50`}
          >
            {isSaving ? (
              <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : saveSuccess ? (
              <CheckCircle size={14} />
            ) : (
              <Save size={14} />
            )}
            {isSaving ? t('loading') : saveSuccess ? t('ideas_added') : t('save_settings')}
          </button>
        </div>
      </div>

      <div className="flex gap-6">
        {/* Sidebar */}
        <div className="w-56 flex-shrink-0">
          <div className="bg-mango-card rounded-xl border border-mango-border shadow-sm p-2 sticky top-24">
            {sections.map((section) => (
              <button
                key={section.key}
                onClick={() => setActiveSection(section.key)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-semibold transition-all ${
                  activeSection === section.key
                    ? "bg-mango-accent/10 text-mango-accent"
                    : "text-mango-text-muted hover:text-mango-primary hover:bg-mango-bg"
                }`}
              >
                {section.icon}
                {section.label}
              </button>
            ))}
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 space-y-5">
          {/* General */}
          {activeSection === "general" && (
            <div className="bg-mango-card rounded-xl border border-mango-border shadow-sm">
              <div className="p-5 border-b border-mango-border">
                <h2 className="text-base font-bold flex items-center gap-2">
                  <Globe size={16} className="text-mango-accent" />
                  {t('settings_general')}
                </h2>
              </div>
              <div className="p-5 space-y-5">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-bold">{t('settings_default_currency')}</div>
                    <div className="text-xs text-mango-text-muted mt-0.5">{t('settings_currency_desc')}</div>
                  </div>
                  <select
                    value={settings.currency}
                    onChange={(e) => updateSetting("currency", e.target.value as Currency)}
                    className="border border-mango-border rounded-lg px-3 py-2 text-sm bg-mango-card text-mango-text focus:ring-2 focus:ring-mango-accent outline-none"
                  >
                    <option value="USD">USD ($)</option>
                    <option value="ARS">ARS ($)</option>
                    <option value="EUR">EUR (€)</option>
                  </select>
                </div>

                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-bold">{t('language')}</div>
                    <div className="text-xs text-mango-text-muted mt-0.5">{t('language')}</div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => setLanguage("es")}
                      className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${t('spanish') === t('spanish') && (localStorage.getItem("mango_lang") === "es") ? 'bg-mango-accent text-mango-primary' : 'bg-mango-bg text-mango-text-muted hover:bg-mango-border/30'}`}
                    >
                      {t('spanish')}
                    </button>
                    <button
                      onClick={() => setLanguage("en")}
                      className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${localStorage.getItem("mango_lang") === "en" ? 'bg-mango-accent text-mango-primary' : 'bg-mango-bg text-mango-text-muted hover:bg-mango-border/30'}`}
                    >
                      {t('english')}
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-bold">{t('settings_refresh_interval')}</div>
                    <div className="text-xs text-mango-text-muted mt-0.5">{t('settings_refresh_desc')}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Clock size={14} className="text-mango-text-muted" />
                    <select
                      value={settings.refreshInterval}
                      onChange={(e) => updateSetting("refreshInterval", parseInt(e.target.value) as RefreshInterval)}
                      className="border border-mango-border rounded-lg px-3 py-2 text-sm bg-mango-card text-mango-text focus:ring-2 focus:ring-mango-accent outline-none"
                    >
                      <option value={15}>15 {t('seconds')}</option>
                      <option value={30}>30 {t('seconds')}</option>
                      <option value={60}>1 {t('minute')}</option>
                      <option value={120}>2 {t('minutes')}</option>
                    </select>
                  </div>
                </div>

                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-bold">{t('settings_decimals')}</div>
                    <div className="text-xs text-mango-text-muted mt-0.5">{t('settings_decimals_desc')}</div>
                  </div>
                  <select
                    value={settings.showDecimalPlaces}
                    onChange={(e) => updateSetting("showDecimalPlaces", parseInt(e.target.value))}
                    className="border border-mango-border rounded-lg px-3 py-2 text-sm bg-mango-card text-mango-text focus:ring-2 focus:ring-mango-accent outline-none"
                  >
                    {[0,1,2,3,4].map(n => <option key={n} value={n}>{n}</option>)}
                  </select>
                </div>
              </div>
            </div>
          )}

          {/* Appearance */}
          {activeSection === "appearance" && (
            <div className="bg-mango-card rounded-xl border border-mango-border shadow-sm">
              <div className="p-5 border-b border-mango-border">
                <h2 className="text-base font-bold flex items-center gap-2">
                  <Palette size={16} className="text-mango-accent" />
                  {t('settings_appearance')}
                </h2>
              </div>
              <div className="p-5 space-y-5">
                <div className="text-sm font-bold">{t('settings_theme_desc')}</div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {[
                    { key: "system", label: t('theme_system'), icon: <Monitor size={20} />, desc: language === 'es' ? "Oscuro profesional" : "Pro dark mode" },
                    { key: "mango", label: "Mango 🥭", icon: <span className="text-2xl">🥭</span>, desc: language === 'es' ? "Cálido y vibrante" : "Warm & vibrant" },
                    { key: "light", label: t('theme_light'), icon: <Sun size={20} />, desc: language === 'es' ? "Clásico y limpio" : "Classic & clean" },
                    { key: "dark", label: t('theme_dark'), icon: <Moon size={20} />, desc: language === 'es' ? "Oscuro elegante" : "Elegant dark" },
                  ].map((t_mode) => (
                    <button
                      key={t_mode.key}
                      onClick={() => updateSetting("theme", t_mode.key as ThemeMode)}
                      className={`flex flex-col items-center gap-2 p-5 rounded-xl border-2 transition-all ${
                        currentTheme === t_mode.key
                          ? "border-mango-accent bg-mango-accent/5 text-mango-accent shadow-md"
                          : "border-mango-border text-mango-text-muted hover:border-mango-accent/50 hover:bg-mango-bg"
                      }`}
                    >
                      <div className="mb-1">
                        {t_mode.icon}
                      </div>
                      <span className="text-xs font-bold">{t_mode.label}</span>
                      <span className="text-[10px] text-mango-text-muted">{t_mode.desc}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
