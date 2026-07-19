import { proxyRequest } from "../../../../lib/backend";

export async function POST(request) {
  return proxyRequest(request, "/api/economics/calculate");
}
