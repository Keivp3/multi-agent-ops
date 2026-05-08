import { useEffect, useRef, useCallback } from 'react';
import { createWebSocket } from '../services/api';

type MessageHandler = (event: string, data: any) => void;

export function useWebSocket(handler: MessageHandler) {
  const wsRef = useRef<WebSocket | null>(null);
  const handlerRef = useRef(handler);
  handlerRef.current = handler;

  const connect = useCallback(() => {
    const ws = createWebSocket();
    wsRef.current = ws;

    ws.onopen = () => console.log('WebSocket connected');

    ws.onmessage = (event) => {
      try {
        const { event: evt, data } = JSON.parse(event.data);
        handlerRef.current(evt, data);
      } catch (e) {
        console.error('WebSocket message parse error:', e);
      }
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected, reconnecting in 3s...');
      setTimeout(connect, 3000);
    };

    ws.onerror = (err) => console.error('WebSocket error:', err);
  }, []);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
    };
  }, [connect]);

  return wsRef;
}
