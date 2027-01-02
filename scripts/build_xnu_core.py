"""Build Marble's arm64e RELEASE core archive in a staged UniXNU tree on macOS."""
import os
from pathlib import Path
import subprocess

from unixnu import cli, feeds, kernel, patches, tree


def main():
    device = Path(__file__).resolve().parents[1]
    ctx = cli.Context(cli.parser().parse_args(['defconfig', 'marble_defconfig', '-D', str(device)]))
    cli.cmd_defconfig(ctx)
    # The full device series is based on XNU 11417. Keep the public core independent.
    ctx.board['kernel']['patch_series'] = ['arch:patches/xnu/series', 'device:patches/xnu-12377/core.series']
    modules = feeds.resolve(ctx)
    feeds.fetch(ctx, modules, only={'xnu', 'libplatform', 'libdispatch', 'AvailabilityVersions'})
    tree.assemble(ctx, modules)
    os.environ.update(kernel.version_env(modules, ctx))
    os.environ.update(kernel.xnu_env(ctx))
    profile = ctx.board['os']
    if profile['arch'] != 'arm64e' or ctx.board['arch']['page_size'] != 16384 or not ctx.config['XNU_ARM64_16K_PAGES']:
        raise ValueError('Expected the arm64e 16 KiB Marble configuration')
    os.environ['UNIXNU_PATCH_LIST'] = str(patches.prepare(ctx, modules))
    os.environ.pop('GITHUB_TOKEN', None)
    root = ctx.tree
    sdk = root / '.cache/fakeroot'
    # Reuse the SDK and firehose setup without requesting a DEVELOPMENT kernel link.
    subprocess.run(['bash', 'scripts/build-xnu-4k-baseline.sh'], check=True, cwd=root,
                   env=dict(os.environ, XNU_BOOTSTRAP='1', XNU_BUILD_TARGET='exporthdrs', JOBS=str(ctx.jobs)))
    build = root / 'build/xnu'
    # Pass the page size to both C and assembly. CFLAGS_EXTRA only reaches C/C++.
    flags = '-DXNU_NATIVE_PAN=1 -DXNU_BOOT_PROGRESS=0 -DXNU_ARM64_16K_PAGES=1'
    if ctx.config['XNU_ARMCPU']:
        flags += ' -DXNU_ARMCPU=1'
    if ctx.config['XNU_CRYPTO_BOOTSTRAP'] == 'source':
        flags += ' -DXNU_SOURCE_CORECRYPTO14=1'
    subprocess.run([
        'make', '-C', '.cache/xnu-work', 'build', 'SDKROOT=iphoneos', 'ARCH_CONFIGS=ARM64',
        'MACHINE_CONFIGS=BCM2837', 'KERNEL_CONFIGS=RELEASE', 'MARBLE_CORE_ARCHIVE=1',
        'ARCH_STRING_FOR_CURRENT_MACHINE_CONFIG=arm64e', 'LARGE_MEMORY_DEFINE=-UARM_LARGE_MEMORY',
        'ARM64_LINK_ADDR=0xfffffff007004000', 'ARM64_PLKSEG_ADDR=0xfffffff004004000',
        f'DEPLOYMENT_TARGET_FLAGS=-miphoneos-version-min={profile["ios_version"]} -DXNU_TARGET_OS_IOS {flags}',
        f'RC_DARWIN_KERNEL_VERSION={profile["darwin"]}', f'RC_ProjectSourceVersion={profile["xnu_version"]}',
        'copyio.o_CFLAGS_ADD=-march=armv8.1-a', 'pcb.o_CFLAGS_ADD=-march=armv8.1-a',
        'start.o_SFLAGS_ADD=-DXNU_NATIVE_ARCH_TIMER=1', 'BUILD_LTO=0', 'BOUND_CHECKS=0', 'BUILD_WERROR=0',
        f'MAKEJOBS=-j{ctx.jobs}', f'OBJROOT={build}/ios-release-obj',
        f'SYMROOT={build}/ios-release-sym', f'DSTROOT={build}/ios-release-dst',
    ], check=True, cwd=root, env=dict(os.environ, KERNEL_SDKROOT=str(sdk),
                                     XNU_AVAILABILITY_PL=str(sdk / 'usr/local/libexec/availability.pl')))
    obj = build / 'ios-release-obj/RELEASE_ARM64_BCM2837'
    archive = obj / 'marble-core.a'
    assym = (obj / 'osfmk/RELEASE/assym.s').read_text().splitlines()
    if '#define PGBYTES_NUM 16384' not in assym:
        raise ValueError('XNU did not generate 16 KiB ARM page constants')
    subprocess.run(['xcrun', 'lipo', archive, '-verify_arch', 'arm64e'], check=True)
    members = subprocess.check_output(['xcrun', 'ar', 't', archive], text=True).splitlines()
    expected = {Path(path).name for path in (obj / 'link.filelist').read_text().splitlines() if path}
    missing = expected.union({'version.o', 'lastkerneldataconst.o', 'lastkernelconstructor.o'}) - set(members)
    if missing:
        raise ValueError(f'Missing kernel objects: {sorted(missing)}')
    print(f'{archive.name}: {len(members)} members, {archive.stat().st_size} bytes, arm64e, 16 KiB pages')


if __name__ == '__main__':
    main()
