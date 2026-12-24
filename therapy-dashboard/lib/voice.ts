'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { signal } from './scene';

const LONGEST_MS = 120_000;

/** Records one spoken message. The live volume moves the thread on screen. */
export function useRecorder(onDone: (audio: Blob) => void) {
  const [recording, setRecording] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const cancelled = useRef(false);
  const done = useRef(onDone);
  done.current = onDone;

  const stop = useCallback(() => {
    if (recorder.current?.state === 'recording') recorder.current.stop();
  }, []);

  const start = useCallback(async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    const audio = new AudioContext();
    const analyser = audio.createAnalyser();
    analyser.fftSize = 512;
    audio.createMediaStreamSource(stream).connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);
    const measure = () => {
      analyser.getByteTimeDomainData(samples);
      const power = samples.reduce((sum, v) => sum + ((v - 128) / 128) ** 2, 0) / samples.length;
      signal.level = Math.min(1, Math.sqrt(power) * 5);
    };
    // A timer, because page animation frames stop while a headset is in use
    const meter = setInterval(measure, 33);

    const type = ['audio/webm', 'audio/mp4'].find((t) => MediaRecorder.isTypeSupported(t));
    const media = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const parts: Blob[] = [];
    const limit = setTimeout(() => media.state === 'recording' && media.stop(), LONGEST_MS);
    media.ondataavailable = (e) => parts.push(e.data);
    media.onstop = () => {
      clearTimeout(limit);
      clearInterval(meter);
      signal.level = 0;
      stream.getTracks().forEach((t) => t.stop());
      audio.close();
      setRecording(false);
      if (!cancelled.current) done.current(new Blob(parts, { type: media.mimeType }));
    };
    cancelled.current = false;
    recorder.current = media;
    media.start();
    setRecording(true);
  }, []);

  useEffect(() => () => {
    cancelled.current = true;
    stop();
  }, [stop]);
  return { recording, start, stop };
}

/** Reads a reply aloud with a voice installed on this device. */
export function readAloud(text: string) {
  if (!('speechSynthesis' in window)) return;
  hush();
  const speech = new SpeechSynthesisUtterance(text);
  const voices = speechSynthesis.getVoices().filter((v) => v.lang.startsWith('en') && v.localService);
  speech.voice = voices.find((v) => /natural|aria|jenny|samantha/i.test(v.name)) || voices[0] || null;
  speech.rate = 0.94;
  speech.onboundary = () => {
    signal.level = 0.55;
    setTimeout(() => { signal.level = 0.12; }, 130);
  };
  speech.onend = speech.onerror = () => { signal.level = 0; };
  speechSynthesis.speak(speech);
}
export function hush() {
  if ('speechSynthesis' in window) speechSynthesis.cancel();
  signal.level = 0;
}
