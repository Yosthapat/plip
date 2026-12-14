/** Mirrors app/errors.py ErrorCode. */
export type ErrorCode = 'not_member' | 'read_only' | 'not_found' | 'validation' | 'upstream_unavailable'

export interface ApiErrorBody {
  error: { code: ErrorCode; message: string }
}
