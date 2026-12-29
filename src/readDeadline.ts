// Bound read-only RPCs so a disconnected Decky session cannot hold a
// polling gate forever. Never use this to replay a mutating request.
export async function readWithin<T>(request: Promise<T>, ms: number, label: string): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    return await Promise.race([
      request,
      new Promise<never>((_, reject) => {
        timer = setTimeout(() => reject(Error(label + " 응답이 지연됩니다. 다시 시도하세요.")), ms);
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}
