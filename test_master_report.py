import os, sys, time
os.environ['API_OPENCODE'] = 'sk-6XMByq2eBBYTq5C3HsqCXZKdRUQEmHPjWxHGMyyFtOOv5RTEkuUcftpZcZjDLAHw'
os.environ['OPENCODE_MODEL'] = 'qwen3.6-plus'
sys.path.insert(0, '/app')

from backend.api.services.ai_clients import get_best_available_client
from src.data_pipeline import DataPipeline
from src.analysis.master_report import run_master_report

print('[TEST] Getting AI client...')
client = get_best_available_client()
print(f'[TEST] Client: {type(client).__name__}, model={client.model}')

print('[TEST] Creating pipeline...')
pipeline = DataPipeline()

print('[TEST] Running master report for JPM...')
start = time.time()
try:
    result = run_master_report('JPM', client, pipeline)
    elapsed = time.time() - start
    print(f'[TEST] SUCCESS in {elapsed:.1f}s')
    print(f'[TEST] Keys: {list(result.keys())}')
    print(f'[TEST] has verdict: {"verdict" in result}')
    print(f'[TEST] has canslim: {"canslim" in result}')
    print(f'[TEST] errors: {result.get("errors", {})}')
except Exception as e:
    elapsed = time.time() - start
    import traceback
    print(f'[TEST] FAILED after {elapsed:.1f}s')
    traceback.print_exc()
