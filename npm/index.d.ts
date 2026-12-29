export interface PreSwapResult {
  action: 'PROCEED' | 'WARN' | 'BLOCK';
  verdict: string;
  threatScore: number;
  technicalRisk?: 'confirmed' | 'not_confirmed' | 'low';
  certificationStatus?: 'quarantined_uncertified' | 'uncertified';
  quarantined?: boolean;
  reason: string;
  reportUrl?: string;
  upgrade?: unknown;
  latencyMs: number;
}
export function checkPreSwap(chain: string, contract: string): Promise<PreSwapResult>;
export function checkToken(params: { chain: string; contract: string }): Promise<PreSwapResult>;
export function tokenStatus(chain: string, contract: string): Promise<any>;
export function quarantineFeed(limit?: number, chain?: string): Promise<any>;
export function funnelDaily(day?: string): Promise<any>;
export function normalizeAddress(contract: string): string | null;
