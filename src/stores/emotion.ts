import { defineStore } from 'pinia';
import { Preferences } from '@capacitor/preferences';
import { loadLLMConfig } from '@/api';
import { apiSSE } from '@/config/network';

export interface ChatMessage {
  id: string;
  role: 'user' | 'can';
  type: 'text' | 'image';
  content: string;
  time: number;
  sealed: boolean;
  status?: 'sending' | 'success' | 'error';
  isNightSummary?: boolean;
}

export interface NightRecord {
  day: string;
  content: string;
  time: number;
}

export interface Profile {
  birthday: string;
  gender: '' | '男' | '女';
  bio: string;
}

interface Settings {
  openTime: string;
  threshold: number;
}

const CHAT_HISTORY_KEY = 'chat_history';

const todayKey = () => {
  const d = new Date();
  return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
};

function calcAge(birth: string): number {
  if (!birth) return 0;
  const [y, m, d] = birth.split('-').map(Number);
  const now = new Date();
  let age = now.getFullYear() - y;
  if (now.getMonth() + 1 < m || (now.getMonth() + 1 === m && now.getDate() < d)) age -= 1;
  return Math.max(0, age);
}

function loadJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch { return fallback; }
}
function saveJson(key: string, val: any) { localStorage.setItem(key, JSON.stringify(val)); }

const ONE_MONTH_MS = 30 * 24 * 60 * 60 * 1000;
function pruneNightRecords(records: NightRecord[]): NightRecord[] {
  const cutoff = Date.now() - ONE_MONTH_MS;
  return records.filter(r => Number(r.time || 0) >= cutoff);
}

export const useEmotionStore = defineStore('emotion', {
  state: () => ({
    messages: [] as ChatMessage[],
    today: todayKey(),
    canUnlockedDay: '' as string,
    openedToday: false,
    firstDayOfUse: '' as string,
    daysUsed: 1,
    typing: false,
    chatMode: false,
    settings: loadJson<Settings>('can_settings', {
      openTime: '20:00',
      threshold: 8,
    }),
    profile: loadJson<Profile>('can_profile', {
      birthday: '',
      gender: '',
      bio: '',
    }),
    nightRecords: pruneNightRecords(loadJson<NightRecord[]>('can_night_records', [])),
  }),
  getters: {
    recordCount(state): number {
      return state.messages.filter(m => m.role === 'user').length;
    },
    canOpen(state): boolean {
      if (state.canUnlockedDay === state.today) return true;
      const [hh, mm] = state.settings.openTime.split(':').map(Number);
      const now = new Date();
      const setT = new Date();
      setT.setHours(hh, mm, 0, 0);
      const timeOk = now.getTime() >= setT.getTime();
      const recOk = state.messages.filter(m => m.role === 'user').length >= state.settings.threshold;
      return timeOk && recOk;
    },
    timeReached(state): boolean {
      const [hh, mm] = state.settings.openTime.split(':').map(Number);
      const now = new Date();
      const setT = new Date();
      setT.setHours(hh, mm, 0, 0);
      return now.getTime() >= setT.getTime();
    },
    thresholdReached(state): boolean {
      return state.messages.filter(m => m.role === 'user').length >= state.settings.threshold;
    },
  },
  actions: {
    async loadHistory() {
      try {
        if (this.messages.length > 0) {
          return;
        }
        const { value } = await Preferences.get({ key: CHAT_HISTORY_KEY });
        if (value) {
          const parsed = JSON.parse(value) as ChatMessage[];
          const seen = new Set<string>();
          const unique = parsed.filter(m => {
            if (seen.has(m.id)) return false;
            seen.add(m.id);
            return true;
          });
          this.messages = unique;
        }
      } catch (e) {
        console.error('[loadHistory] 解析聊天记录失败', e);
        this.messages = [];
      }
    },

    async saveHistory() {
      try {
        await Preferences.set({
          key: CHAT_HISTORY_KEY,
          value: JSON.stringify(this.messages),
        });
      } catch (e) {
        console.error('保存聊天记录失败', e);
      }
    },

    ensureToday() {
      const t = todayKey();
      if (this.today !== t) {
        this.today = t;
        this.messages = [];
        this.openedToday = false;
        this.chatMode = false;
        this.canUnlockedDay = '';
        if (!this.firstDayOfUse) this.firstDayOfUse = t;
        else this.daysUsed += 1;
      }
    },

    addUserText(text: string) {
      this.ensureToday();
      this.messages.push({
        id: 'u-' + Date.now(),
        role: 'user', type: 'text', content: text,
        time: Date.now(), sealed: true,
        status: 'success',
      });
    },

    addUserImage(url: string) {
      this.ensureToday();
      this.messages.push({
        id: 'u-' + Date.now(),
        role: 'user', type: 'image', content: url,
        time: Date.now(), sealed: true,
        status: 'success',
      });
    },

    startNightStream() {
      this.ensureToday();
      this.openedToday = true;
      this.typing = true;
      this.chatMode = true;
      const statusMsg: ChatMessage = {
        id: 'status-' + Date.now(),
        role: 'can', type: 'text', content: '',
        time: Date.now(), sealed: true,
      };
      this.messages.push(statusMsg);
    },

    replaceStatusWithContent() {
      const idx = this.messages.findIndex(m => m.id.startsWith('status-'));
      if (idx !== -1) {
        this.messages.splice(idx, 1, {
          id: 'ai-' + Date.now(),
          role: 'can', type: 'text', content: '',
          time: Date.now(), sealed: true,
          isNightSummary: true,
        });
      }
    },

    appendNightChar(char: string) {
      const ai = this.messages.find(m => m.role === 'can' && m.id.startsWith('ai-'));
      if (ai) {
        ai.content += char;
      } else {
        this.replaceStatusWithContent();
        const newAi = this.messages.find(m => m.role === 'can' && m.id.startsWith('ai-'));
        if (newAi) newAi.content += char;
      }
    },

    finishNightStream() {
      this.typing = false;
      const ai = this.messages.find(m => m.role === 'can' && m.isNightSummary);
      if (ai && ai.content) {
        this.nightRecords.unshift({
          day: this.today,
          content: ai.content,
          time: Date.now(),
        });
        this.pruneNightRecords();
        saveJson('can_night_records', this.nightRecords);
      }
    },

    pruneNightRecords() {
      this.nightRecords = pruneNightRecords(this.nightRecords);
      saveJson('can_night_records', this.nightRecords);
    },

    deleteNightRecords(times: number[]) {
      const selected = new Set(times);
      this.nightRecords = this.nightRecords.filter(r => !selected.has(r.time));
      saveJson('can_night_records', this.nightRecords);
    },

    addChatUser(text: string) {
      this.ensureToday();
      this.messages.push({
        id: 'u-' + Date.now(),
        role: 'user', type: 'text', content: text,
        time: Date.now(), sealed: true,
        status: 'sending',
      });
    },

    startChatAIMessage() {
      this.messages.push({
        id: 'chat-' + Date.now(),
        role: 'can', type: 'text', content: '',
        time: Date.now(), sealed: true,
      });
    },

    appendChatChar(char: string) {
      const msgs = this.messages;
      for (let i = msgs.length - 1; i >= 0; i--) {
        if (msgs[i].role === 'can' && !msgs[i].isNightSummary) {
          msgs[i].content += char;
          return;
        }
      }
      this.messages.push({
        id: 'chat-' + Date.now(),
        role: 'can', type: 'text', content: char,
        time: Date.now(), sealed: true,
      });
    },

    startChatStream() {
      this.typing = true;
    },

    finishChatStream() {
      this.typing = false;
    },

    removeStatusMessage() {
      const idx = this.messages.findIndex(m => m.id.startsWith('status-'));
      if (idx !== -1) this.messages.splice(idx, 1);
    },

    async endChat() {
      this.messages = [];
      this.openedToday = false;
      this.chatMode = false;
      this.typing = false;
      this.canUnlockedDay = '';
      await Preferences.remove({ key: CHAT_HISTORY_KEY });
    },

    async triggerOpenCan() {
      this.ensureToday();

      // 1. 先在修改状态前收集用户日志，避免 status 占位消息干扰链路排查
      const rawLogs = this.messages
        .filter(m => m.role === 'user')
        .map(m => m.type === 'text' ? m.content : '[图片]');
      let logsText = rawLogs.join('\n');
      if (logsText.length > 1500) {
        logsText = logsText.slice(-1500);
      }
      const logs = logsText.split('\n').filter(Boolean);
      const llmConfig = await loadLLMConfig();

      // 2. 复用原有稳定入口，统一创建 status 占位、chatMode、openedToday、typing
      this.startNightStream();

      let receivedAny = false;
      try {
        await apiSSE('/api/open-can', { logs, llm_config: llmConfig }, {
          onMessage: (ch: string) => {
            receivedAny = true;
            this.appendNightChar(ch);
          },
          onError: (e: Error) => {
            console.error('[triggerOpenCan] SSE onError:', e);
            this.typing = false;
          },
          onDone: () => {
            if (!receivedAny) {
              this.appendNightChar('今天的罐子有点安静，但我还是在这里。先抱抱你，等你想说的时候，我会继续听。');
            }
            this.finishNightStream();
          },
        }, 120_000);

        // onDone 内已处理收尾和空内容兜底，这里不要重复追加。
      } catch (e) {
        console.error('[triggerOpenCan] SSE 失败', e);
        const ai = this.messages.find(m => m.role === 'can' && m.id.startsWith('ai-'));
        if (!ai || !ai.content.trim()) {
          this.appendNightChar('罐罐刚刚卡了一下，但没有丢下你。今天先轻轻收好，等网络顺一点我再慢慢说。');
        }
        this.typing = false;
      }
    },
    openCan(_nightText: string) {},
    clearAIIfNextDay() {
      const t = todayKey();
      if (this.today !== t) this.ensureToday();
    },
    saveSettings(s: Partial<Settings>) {
      this.settings = { ...this.settings, ...s };
      saveJson('can_settings', this.settings);
    },
    saveProfile(p: Partial<Profile>) {
      this.profile = { ...this.profile, ...p };
      saveJson('can_profile', this.profile);
    },
  },
});
