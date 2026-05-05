<template>
  <div
    ref="wrapRef"
    class="relative h-[140px] w-[72px] overflow-hidden touch-none select-none"
    @touchstart.passive="onStart"
    @touchmove.passive="onMove"
    @touchend="onEnd"
    @mousedown="onStart"
    @mousemove="onMove"
    @mouseup="onEnd"
    @mouseleave="onEnd"
    @wheel.prevent="onWheel"
  >
    <!-- 上下渐隐遮罩 -->
    <div class="pointer-events-none absolute inset-0 z-10"
      style="background: linear-gradient(180deg, rgba(255,255,255,.95) 0%, rgba(255,255,255,0) 30%, rgba(255,255,255,0) 70%, rgba(255,255,255,.95) 100%);"
    ></div>
    <!-- 中心高亮线 -->
    <div class="pointer-events-none absolute left-2 right-2 top-1/2 -translate-y-1/2 h-[36px] rounded-lg bg-neutral-900/5 z-[5]"></div>
    <!-- 滚轮项 -->
    <div
      class="absolute left-0 right-0"
      :style="{ top: `calc(50% - ${ITEM_H / 2}px)`, transform: `translateY(${offset}px)`, transition: animating ? 'transform .28s cubic-bezier(.2,.8,.2,1)' : 'none' }"
    >
      <div
        v-for="(it, i) in items"
        :key="i"
        class="flex items-center justify-center text-[15px]"
        :class="i === index ? 'text-neutral-900 font-semibold' : 'text-neutral-300'"
        :style="{ height: `${ITEM_H}px` }"
      >{{ it }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';

const props = defineProps<{
  items: string[];
  modelValue: number; // 实际值（不是索引）
}>();
const emit = defineEmits<{ (e: 'update:modelValue', v: number): void }>();

const ITEM_H = 36;

const wrapRef = ref<HTMLElement | null>(null);
const offset = ref(0);
const animating = ref(false);

// 将 modelValue 映射到索引
const index = computed(() => {
  const target = Number(props.modelValue);
  const idx = props.items.findIndex(it => {
    // 支持 "2000年" -> 2000, "1次" -> 1, "3条" -> 3 等格式
    const num = parseInt(it.replace(/[^0-9-]/g, ''), 10);
    return num === target;
  });
  return idx >= 0 ? idx : 0;
});

// 同步位置
watch(index, (i) => {
  offset.value = -i * ITEM_H;
}, { immediate: true });

defineExpose({ scrollToIndex });

let startY = 0, startOff = 0;

function onStart(e: TouchEvent | MouseEvent) {
  const clientY = 'touches' in e ? e.touches[0].clientY : e.clientY;
  startY = clientY;
  startOff = offset.value;
  animating.value = false;
}
function onMove(e: TouchEvent | MouseEvent) {
  if (!startY) return;
  const clientY = 'touches' in e ? e.touches[0].clientY : e.clientY;
  const dy = clientY - startY;
  offset.value = startOff + dy;
}
function onEnd() {
  startY = 0;
  snap();
}
function onWheel(e: WheelEvent) {
  e.preventDefault();
  offset.value -= e.deltaY * 0.5;
  snap();
}

function scrollToIndex(i: number) {
  const clamped = Math.max(0, Math.min(i, props.items.length - 1));
  animating.value = true;
  offset.value = -clamped * ITEM_H;
}

function snap() {
  const max = 0;
  const min = -(props.items.length - 1) * ITEM_H;
  // 阻尼：超出范围时回弹
  if (offset.value > max + ITEM_H * 0.5) {
    offset.value = max;
    animating.value = true;
    emit('update:modelValue', parseInt(props.items[0].replace(/[^0-9-]/g, ''), 10));
    return;
  }
  if (offset.value < min - ITEM_H * 0.5) {
    offset.value = min;
    animating.value = true;
    const last = props.items[props.items.length - 1];
    emit('update:modelValue', parseInt(last.replace(/[^0-9-]/g, ''), 10));
    return;
  }
  // 吸附到最近项
  const i = Math.round(-offset.value / ITEM_H);
  const clamped = Math.max(0, Math.min(i, props.items.length - 1));
  offset.value = -clamped * ITEM_H;
  animating.value = true;
  emit('update:modelValue', parseInt(props.items[clamped].replace(/[^0-9-]/g, ''), 10));
}
</script>
