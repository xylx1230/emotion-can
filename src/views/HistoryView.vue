<template>
  <div class="w-screen h-screen flex flex-col bg-gradient-to-b from-warmbg to-warmbg2">
    <!-- 顶栏 -->
    <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/90 backdrop-blur z-20 border-b border-neutral-100/50">
      <button
        v-if="!selectMode"
        class="w-10 h-10 flex items-center justify-center text-neutral-600 active:scale-90 transition"
        @click="router.back()"
        aria-label="返回"
      >
        <svg viewBox="0 0 24 24" class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 6l-6 6 6 6"/>
        </svg>
      </button>
      <button
        v-else
        class="min-w-[44px] h-10 px-3 flex items-center justify-center text-[14px] text-neutral-500 active:scale-95 transition"
        @click="exitSelectMode"
      >取消</button>

      <span class="text-[16px] text-neutral-800 font-medium">
        {{ selectMode ? `已选择 ${selectedTimes.size} 条` : '开罐记录' }}
      </span>

      <button
        v-if="selectMode"
        class="min-w-[44px] h-10 px-3 flex items-center justify-center text-[14px] transition"
        :class="selectedTimes.size ? 'text-red-500 active:scale-95' : 'text-neutral-300'"
        :disabled="!selectedTimes.size"
        @click="showDeleteConfirm = true"
      >删除</button>
      <div v-else class="w-10 h-10"></div>
    </header>

    <!-- 搜索栏 -->
    <div class="px-3 py-2">
      <div class="flex items-center gap-2 bg-white/70 rounded-2xl px-3 py-2 shadow-sm">
        <svg viewBox="0 0 24 24" class="w-4 h-4 text-neutral-400" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8"/>
          <path d="M21 21l-4.35-4.35"/>
        </svg>
        <input
          v-model="keyword"
          type="text"
          class="flex-1 bg-transparent text-[14px] outline-none"
          placeholder="按日期搜索，如 2026-4-21"
        />
      </div>
      <div class="mt-2 px-1 text-[11px] text-neutral-400">
        仅保留最近一个月的开罐记录，长按记录可多选删除
      </div>
    </div>

    <!-- 记录列表 -->
    <main class="flex-1 overflow-y-auto no-scrollbar px-3 pb-3">
      <div v-if="filteredRecords.length === 0" class="flex items-center justify-center h-40 text-[13px] text-neutral-400">
        还没有开罐记录~
      </div>
      <div v-else class="flex flex-col gap-3">
        <div v-for="group in groupedRecords" :key="group.day">
          <div class="text-[12px] text-neutral-500 px-1 mb-1">{{ group.day }}</div>
          <div class="flex flex-col gap-2">
            <div
              v-for="r in group.items"
              :key="r.time"
              class="relative bg-white/70 rounded-2xl p-3 shadow-sm transition select-none overflow-hidden"
              :class="[
                selectMode ? 'active:scale-[0.99]' : 'active:scale-[0.98]',
                isSelected(r) ? 'ring-1 ring-red-300 bg-red-50/70' : ''
              ]"
              @pointerdown="onPressStart(r)"
              @pointerup="onPressEnd"
              @pointerleave="onPressEnd"
              @pointercancel="onPressEnd"
              @click="handleRecordClick(r)"
            >
              <div v-if="selectMode" class="absolute right-3 top-3 w-5 h-5 rounded-full border flex items-center justify-center transition"
                :class="isSelected(r) ? 'bg-red-500 border-red-500' : 'bg-white/70 border-neutral-300'"
              >
                <svg v-if="isSelected(r)" viewBox="0 0 24 24" class="w-3.5 h-3.5 text-white" fill="none" stroke="currentColor" stroke-width="3">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7"/>
                </svg>
              </div>
              <div class="text-[14px] text-neutral-800 leading-snug line-clamp-2" :class="selectMode ? 'pr-8' : ''">
                {{ r.content }}
              </div>
              <div class="text-[11px] text-neutral-400 mt-1">{{ fmtTime(r.time) }}</div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- 详情弹窗 -->
    <transition name="fade">
      <div
        v-if="detail"
        class="fixed inset-0 z-40 bg-black/40 flex items-center justify-center px-6"
        @click.self="detail = null"
      >
        <div class="bg-white rounded-3xl p-5 max-w-[90vw] w-full shadow-2xl">
          <div class="text-[12px] text-neutral-400 mb-2">{{ detail.day }} · {{ fmtTime(detail.time) }}</div>
          <div class="text-[15px] text-neutral-800 leading-relaxed whitespace-pre-wrap">{{ detail.content }}</div>
          <button
            class="w-full mt-4 h-10 rounded-xl bg-emerald-500 text-white text-[14px] active:scale-95 transition"
            @click="detail = null"
          >关闭</button>
        </div>
      </div>
    </transition>

    <!-- 删除确认弹窗 -->
    <transition name="fade">
      <div
        v-if="showDeleteConfirm"
        class="fixed inset-0 z-50 bg-black/40 flex items-center justify-center px-8"
        @click.self="showDeleteConfirm = false"
      >
        <div class="bg-white rounded-3xl p-5 w-full shadow-2xl text-center">
          <div class="text-[16px] text-neutral-800 mb-2">删除开罐记录</div>
          <div class="text-[13px] text-neutral-500 leading-relaxed">
            确认删除选中的 {{ selectedTimes.size }} 条记录吗？删除后不可恢复。
          </div>
          <div class="flex gap-3 mt-5">
            <button
              class="flex-1 h-10 rounded-xl bg-neutral-100 text-neutral-600 text-[14px] active:scale-95 transition"
              @click="showDeleteConfirm = false"
            >取消</button>
            <button
              class="flex-1 h-10 rounded-xl bg-red-500 text-white text-[14px] active:scale-95 transition"
              @click="confirmDelete"
            >删除</button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useEmotionStore, type NightRecord } from '@/stores/emotion';

const router = useRouter();
const store = useEmotionStore();

const keyword = ref('');
const detail = ref<NightRecord | null>(null);
const selectMode = ref(false);
const showDeleteConfirm = ref(false);
const selectedTimes = ref<Set<number>>(new Set());
let pressTimer: ReturnType<typeof setTimeout> | null = null;
let longPressed = false;

onMounted(() => {
  store.pruneNightRecords();
});

const filteredRecords = computed(() => {
  if (!keyword.value.trim()) return store.nightRecords;
  const k = keyword.value.trim();
  return store.nightRecords.filter(r => r.day.includes(k) || r.content.includes(k));
});

interface Group { day: string; items: NightRecord[]; }
const groupedRecords = computed(() => {
  const map = new Map<string, NightRecord[]>();
  for (const r of filteredRecords.value) {
    if (!map.has(r.day)) map.set(r.day, []);
    map.get(r.day)!.push(r);
  }
  const groups: Group[] = [];
  for (const [day, items] of map) {
    groups.push({ day, items: items.sort((a, b) => b.time - a.time) });
  }
  return groups.sort((a, b) => b.day.localeCompare(a.day));
});

function fmtTime(ts: number): string {
  const d = new Date(ts);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

function openDetail(r: NightRecord) {
  detail.value = r;
}

function isSelected(r: NightRecord) {
  return selectedTimes.value.has(r.time);
}

function toggleSelected(r: NightRecord) {
  const next = new Set(selectedTimes.value);
  if (next.has(r.time)) next.delete(r.time);
  else next.add(r.time);
  selectedTimes.value = next;
}

function enterSelectMode(r: NightRecord) {
  selectMode.value = true;
  const next = new Set<number>();
  next.add(r.time);
  selectedTimes.value = next;
}

function exitSelectMode() {
  selectMode.value = false;
  showDeleteConfirm.value = false;
  selectedTimes.value = new Set();
}

function onPressStart(r: NightRecord) {
  longPressed = false;
  if (pressTimer) clearTimeout(pressTimer);
  pressTimer = setTimeout(() => {
    longPressed = true;
    if (!selectMode.value) enterSelectMode(r);
  }, 520);
}

function onPressEnd() {
  if (pressTimer) {
    clearTimeout(pressTimer);
    pressTimer = null;
  }
}

function handleRecordClick(r: NightRecord) {
  if (longPressed) {
    longPressed = false;
    return;
  }
  if (selectMode.value) {
    toggleSelected(r);
  } else {
    openDetail(r);
  }
}

function confirmDelete() {
  if (!selectedTimes.value.size) return;
  store.deleteNightRecords([...selectedTimes.value]);
  exitSelectMode();
}
</script>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity .2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
