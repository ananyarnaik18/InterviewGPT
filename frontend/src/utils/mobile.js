import { Capacitor } from '@capacitor/core';
import { App as CapApp } from '@capacitor/app';
import { Directory, Filesystem } from '@capacitor/filesystem';
import { Share } from '@capacitor/share';
import { SplashScreen } from '@capacitor/splash-screen';
import { StatusBar, Style } from '@capacitor/status-bar';

export function isNativeApp() {
  return Capacitor.isNativePlatform();
}

export function initMobileShell() {
  if (!Capacitor.isNativePlatform()) {
    return () => {};
  }

  StatusBar.setStyle({ style: Style.Dark }).catch(() => {});
  StatusBar.setBackgroundColor({ color: '#070B14' }).catch(() => {});
  SplashScreen.hide().catch(() => {});

  const backListenerPromise = CapApp.addListener('backButton', ({ canGoBack }) => {
    const path = window.location.pathname;
    const isRoot = path === '/' || path === '/dashboard' || path === '/login';
    if (canGoBack && !isRoot) {
      window.history.back();
    } else {
      CapApp.exitApp();
    }
  });

  return () => {
    backListenerPromise.then((handle) => handle.remove()).catch(() => {});
  };
}

function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Failed to read PDF file.'));
    reader.onloadend = () => {
      const result = String(reader.result || '');
      const base64 = result.includes(',') ? result.split(',')[1] : result;
      resolve(base64);
    };
    reader.readAsDataURL(blob);
  });
}

export async function saveAndDownloadPdf(data, filename) {
  const blob = new Blob([data], { type: 'application/pdf' });

  if (!Capacitor.isNativePlatform()) {
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
    return;
  }

  const base64Data = await blobToBase64(blob);
  const saved = await Filesystem.writeFile({
    path: filename,
    data: base64Data,
    directory: Directory.Cache,
  });

  await Share.share({
    title: filename,
    text: 'Your InterviewGPT Performance Report',
    url: saved.uri,
    dialogTitle: 'Save or Share PDF Report',
  });
}
