#!/usr/bin/env python3
"""Check GPU allocation, mapping and submission with host IOKit fixtures."""
import argparse
from pathlib import Path
import platform
import subprocess

from host_toolchain import host_cc, host_cxx
from target import BUILD

SOURCES = Path(__file__).resolve().parents[1] / 'shared/sources'
OUT = BUILD / 'marble_gpu_host'
FLAGS = ['-O1', '-g', '-Wall', '-Wextra', '-Werror', '-Wno-deprecated-volatile',
         '-Wno-missing-designated-field-initializers', '-fsanitize=address,undefined']
CASES = {
    'memory': ['NativeAdrenoMemory'],
    'smmu_memory': ['NativeAdrenoMemory', 'NativeAdrenoSmmuMemory'],
    'vm': ['NativeAdrenoMemory', 'NativeAdrenoSmmuMemory', 'NativeAdrenoVm'],
    'submit': ['NativeAdrenoMemory', 'NativeAdrenoSmmuMemory', 'NativeAdrenoVm',
               'NativeAdrenoRing', 'NativeAdrenoPreempt', 'NativeAdrenoSubmit'],
    'userclient': ['NativeAdrenoMemory', 'NativeAdrenoSmmuMemory', 'NativeAdrenoVm',
                   'NativeAdrenoRing', 'NativeAdrenoPreempt', 'NativeAdrenoSubmit', 'NativeAdrenoUserClient',
                   'NativeAdrenoTimer'],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tests', nargs='*', help='Case names; defaults to all cases')
    args = parser.parse_args()
    selected = args.tests or list(CASES)
    unknown = set(selected) - CASES.keys()
    if unknown:
        parser.error('Unknown cases: ' + ', '.join(sorted(unknown)))
    if platform.machine().lower() not in ('arm64', 'aarch64') and any(name != 'memory' for name in selected):
        raise SystemExit(
            f'Unsupported host architecture ({platform.machine()}) for GPU cases requiring ARM64 inline dsb; '
            'run "python3 scripts/check_gpu_host.py memory" on x86_64 or use an arm64/aarch64 host.')
    OUT.mkdir(parents=True, exist_ok=True)
    include = OUT / 'include'
    for name in ['IOKit/IOTypes.h', 'IOKit/IOReturn.h', 'IOKit/IOBufferMemoryDescriptor.h',
                 'IOKit/IOLib.h', 'kern/task.h', 'sys/resource_private.h']:
        path = include / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#include "XnuMemoryFixture.h"\n')
    # The board client queries task policy. The host tests expose the GPU role instead.
    (include / 'mach').mkdir(exist_ok=True)
    (include / 'mach/task_policy.h').write_text(
        '#pragma once\nenum { TASK_FOREGROUND_APPLICATION = 1, TASK_BACKGROUND_APPLICATION = 2 };\n')
    (include / 'kern/policy_internal.h').write_text("""#pragma once
#include <mach/task_policy.h>
enum { TASK_POLICY_DARWIN_BG, TASK_POLICY_ROLE };
static inline int proc_get_effective_task_policy(task_t task, int policy) {
    const int role = task_get_gpu_role(task);
    if (policy == TASK_POLICY_DARWIN_BG) return role == 3;
    return role == 4 ? TASK_BACKGROUND_APPLICATION : TASK_FOREGROUND_APPLICATION;
}
""")
    driver = SOURCES / 'Adreno740'
    smmu = SOURCES / 'ArmSmmu4K'
    objects = []
    if any(name != 'memory' for name in selected):
        for stem in ['ArmSmmu4KContext', 'ArmSmmu4KProgram', 'ArmSmmu4KLive', 'ArmSmmu4KStreams']:
            obj = OUT / (stem + '.o')
            subprocess.run([*host_cc(), '-std=c11', *FLAGS, '-c',
                            smmu / (stem + '.c'), '-o', obj], check=True, timeout=90)
            objects.append(obj)
    pm4 = OUT / 'AdrenoPM4.o'
    if any(name in selected for name in ('submit', 'userclient')):
        subprocess.run([*host_cc(), '-std=c11', *FLAGS, '-c',
                        SOURCES / 'AdrenoPM4/AdrenoPM4.c', '-o', pm4], check=True, timeout=90)
    includes = [value for path in [include, driver / 'tests', driver, smmu, SOURCES / 'AdrenoPM4']
                for value in ['-I', str(path)]]
    for name in selected:
        binary = OUT / ('test_' + name)
        linked = objects if name != 'memory' else []
        if name in ('submit', 'userclient'):
            linked = [*linked, pm4]
        command = [*host_cxx(), '-std=c++23', *FLAGS, *includes,
                   driver / 'tests/HostKernelHooks.cpp',
                   *[driver / (stem + '.cpp') for stem in CASES[name]],
                   driver / 'tests' / ('test_' + name + '.cpp'), *linked, '-o', binary]
        result = subprocess.run(command, capture_output=True, text=True, timeout=90)
        (OUT / (name + '_build.log')).write_text(result.stdout + result.stderr)
        if result.returncode:
            print(result.stdout + result.stderr, end='')
            raise SystemExit(result.returncode)
        result = subprocess.run([binary], capture_output=True, text=True, timeout=60)
        (OUT / (name + '.log')).write_text(result.stdout + result.stderr)
        print(name + ': ' + result.stdout + result.stderr, end='', flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
