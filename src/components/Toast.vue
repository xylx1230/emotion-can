<template>
  <transition-group name="toast" tag="div"
    class="fixed left-0 right-0 top-[calc(env(safe-area-inset-top)+12px)] z-[9999] flex flex-col items-center gap-2 pointer-events-none">
    <div
      v-for="t in list"
      :key="t.id"
      class="px-4 py-2 rounded-full bg-black/75 text-white text-[13px] shadow-lg max-w-[86vw] text-center"
    >{{ t.msg }}</div>
  </transition-group>
</template>

<script setup lang="ts">
import { ref, onUnmounted } from 'vue';
import { onToast } from '@/config/network';

interface T { id: number; msg: string; }
const list = ref<T[]>([]);
let seq = 0;

const off = onToast((msg: string) => {
  const id = ++seq;
  list.value.push({ id, msg });
  setTimeout(() => {
    list.value = list.value.filter(x => x.id !== id);
  }, 2400);
});
onUnmounted(() => off());
</script>

<style scoped>
.toast-enter-active, .toast-leave-active { transition: all .25s ease; }
.toast-enter-from { opacity: 0; transform: translateY(-8px); }
.toast-leave-to { opacity: 0; transform: translateY(-8px); }
</style>
