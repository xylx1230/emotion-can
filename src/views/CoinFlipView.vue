<template>
  <div class="w-screen h-screen overflow-hidden bg-[#FAFAF9] flex flex-col select-none">
    <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/80 backdrop-blur z-20">
      <button
        class="text-[14px] text-neutral-700 px-3 py-2 min-h-[40px] min-w-[44px] active:scale-95 transition"
        @click="router.push('/')"
      >
        &lt; 返回
      </button>
      <span class="text-[16px] text-neutral-800">抛硬币</span>
      <div class="w-[68px]"></div>
    </header>

    <main class="relative flex-1 overflow-hidden">
      <div
        class="absolute inset-0 flex items-center justify-center z-10"
        :style="{ opacity: hasFlippedOnce ? 0 : 1, transition: 'opacity 0.5s ease', pointerEvents: 'none' }"
      >
        <div class="hint-text mt-[-28vh]">轻触硬币，交给概率</div>
      </div>

      <div class="absolute left-1/2 bottom-[18%] -translate-x-1/2 w-[74vw] max-w-[336px]">
        <div class="coin-container mx-auto" @click="flipCoin">
          <div class="face front" :style="frontStyle">
            <div class="engrave-one">1</div>
          </div>
          <div class="face back" :style="backStyle">
            <svg viewBox="0 0 200 200" class="flower-mark" aria-hidden="true" style="width: 60%; height: 60%;">
              <defs>
                <radialGradient id="metal-relief" cx="30%" cy="30%" r="70%" fx="30%" fy="30%">
                  <stop offset="0%" style="stop-color:#fcfcfc; stop-opacity:1" />
                  <stop offset="40%" style="stop-color:#e6e6e6; stop-opacity:1" />
                  <stop offset="80%" style="stop-color:#b3b3b3; stop-opacity:1" />
                  <stop offset="100%" style="stop-color:#7a7a7a; stop-opacity:1" />
                </radialGradient>
                <filter id="relief-depth" x="-10%" y="-10%" width="120%" height="120%">
                  <feDropShadow dx="-2" dy="-2" stdDeviation="1.5" flood-color="rgba(255,255,255,0.7)" />
                  <feDropShadow dx="2" dy="2" stdDeviation="1.5" flood-color="rgba(0,0,0,0.3)" />
                </filter>
              </defs>
              <g filter="url(#relief-depth)">
                <path d="M100 40 C120 40, 140 70, 100 100 C60 70, 80 40, 100 40 Z" fill="url(#metal-relief)" stroke="rgba(0,0,0,0.1)" stroke-width="1" />
                <path d="M160 100 C160 120, 130 140, 100 100 C130 60, 160 80, 160 100 Z" fill="url(#metal-relief)" stroke="rgba(0,0,0,0.1)" stroke-width="1" />
                <path d="M100 160 C80 160, 60 130, 100 100 C140 130, 120 160, 100 160 Z" fill="url(#metal-relief)" stroke="rgba(0,0,0,0.1)" stroke-width="1" />
                <path d="M40 100 C40 80, 70 60, 100 100 C70 140, 40 120, 40 100 Z" fill="url(#metal-relief)" stroke="rgba(0,0,0,0.1)" stroke-width="1" />
                <circle cx="100" cy="100" r="8" fill="url(#metal-relief)" stroke="rgba(0,0,0,0.15)" stroke-width="1.5" />
              </g>
            </svg>
          </div>
        </div>
        <div class="pedestal-shadow" :style="shadowStyle"></div>
        <div
          class="mt-6 text-center text-[14px] text-neutral-600 min-h-[22px] tracking-[0.16em]"
          :style="{ opacity: showText ? 1 : 0, transition: 'opacity 0.5s ease' }"
        >
          {{ resultText }}
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';

const router = useRouter();

const isFlipping = ref(false);
const showText = ref(true);
const hasFlippedOnce = ref(false);
const resultText = ref('正面');

let currentRot = 0;
const coinY = ref('0');
const animTransition = ref('none');

const frontStyle = computed(() => ({
  transform: `translateY(${coinY.value}) rotateX(${currentRot}deg)`,
  transition: animTransition.value,
}));

const backStyle = computed(() => ({
  transform: `translateY(${coinY.value}) rotateX(${currentRot + 180}deg)`,
  transition: animTransition.value,
}));

const shadowStyle = ref({
  opacity: '0.82',
  transform: 'scale(0.96)',
  transition: 'transform 0.3s ease, opacity 0.3s ease',
});

function flipCoin() {
  if (isFlipping.value) return;

  isFlipping.value = true;
  showText.value = false;
  hasFlippedOnce.value = true;

  const isHeads = Math.random() > 0.5;
  const spins = 1800;

  let targetRot;
  if (isHeads) {
    targetRot = currentRot + (currentRot % 360 === 0 ? spins : spins + 180);
  } else {
    targetRot = currentRot + (currentRot % 360 === 0 ? spins + 180 : spins);
  }

  const midRot = currentRot + (targetRot - currentRot) / 2;

  resultText.value = isHeads ? '正面' : '反面';

  shadowStyle.value = {
    opacity: '0.28',
    transform: 'scale(1.34)',
    transition: 'transform 0.3s ease, opacity 0.3s ease',
  };

  coinY.value = '-40vh';
  currentRot = midRot;
  animTransition.value = 'transform 0.6s cubic-bezier(0.33, 1, 0.68, 1)';

  setTimeout(() => {
    shadowStyle.value = {
      opacity: '0.82',
      transform: 'scale(0.96)',
      transition: 'transform 0.3s ease, opacity 0.3s ease',
    };
    coinY.value = '0';
    currentRot = targetRot;
    animTransition.value = 'transform 0.6s cubic-bezier(0.32, 0, 0.67, 0)';
  }, 600);

  setTimeout(() => {
    isFlipping.value = false;
    showText.value = true;
  }, 1250);
}
</script>

<style scoped>
.hint-text {
  font-size: 13px;
  color: #a3a3a3;
  letter-spacing: 0.22em;
  user-select: none;
  pointer-events: none;
}

.coin-container {
  width: 120px;
  height: 120px;
  margin: 0 auto;
  position: relative;
  perspective: 1000px;
  -webkit-perspective: 1000px;
  cursor: pointer;
}

.face {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  overflow: hidden;
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
  background-color: #e6e6e6;
  background-image: radial-gradient(circle at 30% 30%, #fcfcfc 0%, #e6e6e6 40%, #b3b3b3 80%, #7a7a7a 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 2px #fff, inset 0 0 5px 4px rgba(0,0,0,0.15), 0 10px 20px rgba(0,0,0,0.1);
}

.face::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(110deg, transparent 35%, rgba(255,255,255,0.2) 45%, rgba(255,255,255,0.6) 50%, rgba(255,255,255,0.2) 55%, transparent 65%);
  mix-blend-mode: overlay;
  pointer-events: none;
}

.engrave-one {
  font-family: 'Times New Roman', serif;
  font-size: 52px;
  font-weight: 600;
  color: #555;
  letter-spacing: 2px;
  text-shadow: 0 1px 2px rgba(255,255,255,0.7), 0 -1px 1px rgba(0,0,0,0.15);
  transform: translateZ(0);
}

.flower-mark {
  width: 62%;
  height: 62%;
  opacity: 0.55;
  transform: translateZ(0);
}

.pedestal-shadow {
  width: 86%;
  height: 14px;
  margin: 12px auto 0;
  border-radius: 50%;
  background: radial-gradient(ellipse at center, rgba(0,0,0,0.22) 0%, rgba(0,0,0,0.08) 50%, transparent 80%);
}
</style>
