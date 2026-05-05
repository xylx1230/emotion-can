import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.lingxi.emotioncan',
  appName: '情绪罐头',
  webDir: 'dist',
  server: {
    cleartext: true,
    androidScheme: "https" // 【关键修改 1】：改回 https，满足麦克风的安全洁癖！
  },
  plugins: {
    CapacitorHttp: {
      enabled: true        // 【关键修改 2】：开启原生网络桥接，让 HTTP 接口照样畅通无阻！
    }
  }
};

export default config;