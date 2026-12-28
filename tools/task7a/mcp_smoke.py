"""Initialize frozen MCP, list its tools and check an archived candidate; no LLM."""
import asyncio, json, shutil
from pathlib import Path
import adapter as a
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    a.configure()
    rd=a.BASE/'preflight/build/mcp-smoke/arch-full/run1'
    sandbox=rd/'worker';sandbox.mkdir(parents=True,exist_ok=True)
    shutil.copy2(a.ROOT/'artifacts/arch/runs/arch/Prob001_zero/Prob001_zero.arch',sandbox/'TopModule.arch')
    cfg=next(iter(a.d.mcp_config(rd,sandbox)['mcpServers'].values()))
    Path(cfg['env']['HOME']).mkdir(parents=True,exist_ok=True)
    before=a.d.learn_store_fingerprint()
    async with stdio_client(StdioServerParameters(command=cfg['command'],args=cfg['args'],env=cfg['env'])) as streams:
        async with ClientSession(*streams) as client:
            info=await client.initialize()
            listing=await client.list_tools()
            entry=next(t for t in listing.tools if t.name=='arch_check')
            args={'files':[str(sandbox/'TopModule.arch')]}
            result=await client.call_tool(entry.name,args)
            record={'server':info.serverInfo.model_dump(),'tool_count':len(listing.tools),'tool':entry.name,
                    'result':result.model_dump(mode='json'),'global_store_unchanged':a.d.learn_store_fingerprint()==before,
                    'private_home':cfg['env']['HOME']}
            a.write_json(a.BASE/'preflight/mcp-smoke.json',record)
            assert not result.isError and record['global_store_unchanged'],record
            print('MCP initialization and arch_check passed; global store unchanged')

if __name__=='__main__':asyncio.run(main())
