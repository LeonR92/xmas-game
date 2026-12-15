import { ApiError } from './apiError'

/** The one place that calls the network for HTTP. Maps every failure to an ApiError. */
export async function request<T>(
  path: string,
  options: { method?: 'GET' | 'POST' | 'PATCH'; body?: unknown; headers?: Record<string, string> } = {},
): Promise<T> {
  const base = useRuntimeConfig().public.apiBase
  try {
    return await $fetch<T>(`${base}${path}`, {
      method: options.method ?? 'GET',
      body: options.body as Record<string, unknown> | undefined,
      headers: options.headers,
      retry: options.method && options.method !== 'GET' ? 0 : 2,
      retryDelay: 400,
      timeout: 10_000,
    })
  } catch (error: unknown) {
    const response = (error as { response?: { status: number; _data?: { error?: { code?: string } } } }).response
    if (response) throw new ApiError(response._data?.error?.code ?? 'generic', response.status)
    throw new ApiError('network', 0)
  }
}
