import { createRouter, createWebHashHistory } from 'vue-router';
import ChatView from '@/views/ChatView.vue';
import OpenCanView from '@/views/OpenCanView.vue';
import HistoryView from '@/views/HistoryView.vue';

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'chat', component: ChatView },
    { path: '/open', name: 'open', component: OpenCanView },
    { path: '/history', name: 'history', component: HistoryView },
    { path: '/coin', name: 'coin', component: () => import('../views/CoinFlipView.vue') },
  ],
});

export default router;
