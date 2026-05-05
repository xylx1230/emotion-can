import { createApp } from 'vue';
import { createPinia } from 'pinia';
import { App as CapApp } from '@capacitor/app';
import App from './App.vue';
import router from './router';
import './style.css';
import { setupKeyboard } from './utils/keyboard';
import { toast } from './config/network';

const app = createApp(App);
app.use(createPinia());
app.use(router);
app.mount('#app');

setupKeyboard();

// 双击退出机制
let lastBackTime = 0;
const EXIT_DOUBLE_TAP_MS = 2000;

CapApp.addListener('backButton', ({ canGoBack }) => {
  if (canGoBack) {
    router.back();
  } else {
    const now = Date.now();
    if (now - lastBackTime < EXIT_DOUBLE_TAP_MS) {
      CapApp.exitApp();
    } else {
      lastBackTime = now;
      toast('再按一次退出');
    }
  }
});
