#!/usr/bin/env python3
"""Write OpenFOAM (v1912) case directories for the fan study.

  make_case.py mesh --h0 0.0512 --out mesh_prod  [--open]      background mesh size h0 [m]; --open = no baffle
  make_case.py run  --mesh mesh_prod --out runs/ring_ccw_prod --rot CCW [--bp 5] [--end 600]

Frame: metres, Z = rotation axis.  CCW = counter-clockwise seen from +Z = omega about +Z positive.
"""
import argparse, math, os, shutil, textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
OMEGA = 1250.0 * 2.0 * math.pi / 60.0      # 130.90 rad/s
RHO, NU = 1.20, 1.5e-5
ZMID = -0.0175                             # block interface, inside the wall slab (z = -0.040 ... +0.005)
NPROC = 4

HEAD = """FoamFile
{{
    version 2.0;
    format ascii;
    class {cls};
    object {obj};
}}
"""


def w(path, cls, obj, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(HEAD.format(cls=cls, obj=obj) + textwrap.dedent(body))


def decompose_dict(case):
    w(f"{case}/system/decomposeParDict", "dictionary", "decomposeParDict", f"""
    numberOfSubdomains {NPROC};
    method hierarchical;
    coeffs {{ n (2 2 1); }}
    """)


def schemes_solution(case, upwind=False, suffix="", start=False):
    """start=True: robust first-order / SIMPLE settings for the first iterations; else second-order / SIMPLEC."""
    divU = "bounded Gauss upwind" if (upwind or start) else "bounded Gauss linearUpwind grad(U)"
    w(f"{case}/system/fvSchemes{suffix}", "dictionary", "fvSchemes", f"""
    ddtSchemes {{ default steadyState; }}
    gradSchemes {{ default Gauss linear; grad(U) cellLimited Gauss linear 1; }}
    divSchemes
    {{
        default none;
        div(phi,U) {divU};
        div(phi,k) bounded Gauss upwind;
        div(phi,omega) bounded Gauss upwind;
        div((nuEff*dev2(T(grad(U))))) Gauss linear;
    }}
    laplacianSchemes {{ default Gauss linear limited corrected 0.33; }}
    interpolationSchemes {{ default linear; }}
    snGradSchemes {{ default limited corrected 0.33; }}
    wallDist {{ method meshWave; }}
    """)
    simple = "nNonOrthogonalCorrectors 0; consistent no;" if start else "nNonOrthogonalCorrectors 0; consistent yes;"
    relax = ("equations { U 0.5; k 0.5; omega 0.5; } fields { p 0.3; }" if start else
             "equations { U 0.8; k 0.7; omega 0.7; } fields { p 0.9; }")
    w(f"{case}/system/fvSolution{suffix}", "dictionary", "fvSolution", f"""
    solvers
    {{
        p {{ solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }}
        "(U|k|omega)" {{ solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0.1; }}
    }}
    SIMPLE {{ {simple} }}
    relaxationFactors {{ {relax} }}
    """)
    w(f"{case}/system/fvOptions", "dictionary", "fvOptions", """
    // safety net for the start-up transient only: tip speed is 13.8 m/s, converged |U| stays far below 40 m/s
    limitU { type limitVelocity; active yes; selectionMode all; max 40; }
    """)


def mesh_case(a):
    case = os.path.join(CFD, a.out)
    h0 = a.h0
    nxy = int(round(1.28 / h0)); nxy += (nxy + 1) % 2          # odd
    nzh = int(round(0.666 / h0))
    L = nxy * h0 / 2.0
    z0, z1 = ZMID - nzh * h0, ZMID + nzh * h0
    os.makedirs(f"{case}/constant/triSurface", exist_ok=True)
    for f in os.listdir(f"{CFD}/geometry"):
        shutil.copy(f"{CFD}/geometry/{f}", f"{case}/constant/triSurface/{f}")
    w(f"{case}/system/blockMeshDict", "dictionary", "blockMeshDict", f"""
    scale 1;
    vertices
    (
        ({-L} {-L} {z0}) ({L} {-L} {z0}) ({L} {L} {z0}) ({-L} {L} {z0})
        ({-L} {-L} {ZMID}) ({L} {-L} {ZMID}) ({L} {L} {ZMID}) ({-L} {L} {ZMID})
        ({-L} {-L} {z1}) ({L} {-L} {z1}) ({L} {L} {z1}) ({-L} {L} {z1})
    );
    blocks
    (
        hex (0 1 2 3 4 5 6 7) ({nxy} {nxy} {nzh}) simpleGrading (1 1 1)
        hex (4 5 6 7 8 9 10 11) ({nxy} {nxy} {nzh}) simpleGrading (1 1 1)
    );
    edges ();
    boundary
    (
        plenumMinus {{ type patch; faces ((0 3 2 1) (0 1 5 4) (1 2 6 5) (2 3 7 6) (3 0 4 7)); }}
        plenumPlus  {{ type patch; faces ((8 9 10 11) (4 5 9 8) (5 6 10 9) (6 7 11 10) (7 4 8 11)); }}
    );
    mergePatchPairs ();
    """)
    w(f"{case}/system/controlDict", "dictionary", "controlDict", """
    application simpleFoam;
    startFrom latestTime; startTime 0; stopAt endTime; endTime 1; deltaT 1;
    writeControl timeStep; writeInterval 1; writeFormat binary; writePrecision 8; writeCompression off;
    timeFormat general; timePrecision 6; runTimeModifiable false;
    """)
    schemes_solution(case)
    decompose_dict(case)
    baffle_geom = "" if a.open else """
        baffleRing.stl { type triSurfaceMesh; name baffleRing; }
        baffleWall.stl { type triSurfaceMesh; name baffleWall; }"""
    baffle_ref = "" if a.open else """
            baffleRing { level (4 4); patchInfo { type wall; } }
            baffleWall { level (1 1); patchInfo { type wall; } }"""
    features = "" if a.open else '{ file "ringEdges.eMesh"; level 5; }'
    w(f"{case}/system/snappyHexMeshDict", "dictionary", "snappyHexMeshDict", f"""
    castellatedMesh true;
    snap true;
    addLayers false;
    geometry
    {{
        rotorBlades.stl {{ type triSurfaceMesh; name rotorBlades; }}
        rotorHub.stl {{ type triSurfaceMesh; name rotorHub; }}
        rotorCap.stl {{ type triSurfaceMesh; name rotorCap; }}{baffle_geom}
        mrfCyl {{ type searchableCylinder; point1 (0 0 -0.038); point2 (0 0 0.003); radius 0.110; }}
        refL1 {{ type searchableCylinder; point1 (0 0 -0.72); point2 (0 0 0.72); radius 0.35; }}
        refL2 {{ type searchableCylinder; point1 (0 0 -0.50); point2 (0 0 0.465); radius 0.21; }}
        refL3 {{ type searchableCylinder; point1 (0 0 -0.16); point2 (0 0 0.125); radius 0.14; }}
        refL4 {{ type searchableCylinder; point1 (0 0 -0.052); point2 (0 0 0.017); radius 0.122; }}
        refGap {{ type searchableCone; point1 (0 0 -0.044); radius1 0.118; innerRadius1 0.104;
                 point2 (0 0 0.009); radius2 0.118; innerRadius2 0.104; }}
    }}
    castellatedMeshControls
    {{
        maxLocalCells 1500000;
        maxGlobalCells 4000000;
        minRefinementCells 20;
        maxLoadUnbalance 0.10;
        nCellsBetweenLevels 2;
        features ( {features} );
        refinementSurfaces
        {{
            rotorBlades {{ level (6 7); patchInfo {{ type wall; }} }}
            rotorHub {{ level (5 6); patchInfo {{ type wall; }} }}
            rotorCap {{ level (5 5); patchInfo {{ type wall; }} }}{baffle_ref}
            mrfCyl {{ level (4 4); cellZone rotorZone; faceZone rotorZoneFaces; cellZoneInside inside; }}
        }}
        resolveFeatureAngle 30;
        refinementRegions
        {{
            refL1 {{ mode inside; levels ((1e15 1)); }}
            refL2 {{ mode inside; levels ((1e15 2)); }}
            refL3 {{ mode inside; levels ((1e15 3)); }}
            refL4 {{ mode inside; levels ((1e15 4)); }}
            refGap {{ mode inside; levels ((1e15 5)); }}
        }}
        locationInMesh (0.0171 0.0093 0.2237);
        allowFreeStandingZoneFaces true;
    }}
    snapControls
    {{
        nSmoothPatch 3;
        tolerance 2.0;
        nSolveIter 30;
        nRelaxIter 5;
        nFeatureSnapIter 10;
        implicitFeatureSnap true;
        explicitFeatureSnap true;
        multiRegionFeatureSnap false;
    }}
    addLayersControls
    {{
        relativeSizes true; layers {{}} expansionRatio 1.2; finalLayerThickness 0.4; minThickness 0.1;
        nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10;
        maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0;
        nLayerIter 50;
    }}
    meshQualityControls
    {{
        maxNonOrtho 65;
        maxBoundarySkewness 20;
        maxInternalSkewness 4;
        maxConcave 80;
        minVol 1e-16;
        minTetQuality 1e-15;
        minArea -1;
        minTwist 0.02;
        minDeterminant 0.001;
        minFaceWeight 0.05;
        minVolRatio 0.01;
        minTriangleTwist -1;
        nSmoothScale 4;
        errorReduction 0.75;
        relaxed {{ maxNonOrtho 75; }}
    }}
    mergeTolerance 1e-6;
    """)
    with open(f"{case}/Allmesh", "w") as fh:
        fh.write(textwrap.dedent(f"""\
        #!/bin/bash
        # blockMesh -> decomposePar -> snappyHexMesh (parallel) -> checkMesh.  Run from this directory.
        cd "$(dirname "$0")" && export WM_PROJECT_DIR=/usr/share/openfoam
        MPI="mpirun --allow-run-as-root --oversubscribe -np {NPROC}"
        rm -rf processor* constant/polyMesh log.*
        blockMesh > log.blockMesh 2>&1 || exit 1
        decomposePar > log.decomposePar 2>&1 || exit 1
        $MPI snappyHexMesh -parallel -overwrite > log.snappyHexMesh 2>&1 || exit 1
        $MPI checkMesh -parallel -constant > log.checkMesh 2>&1
        echo MESH_DONE >> log.checkMesh
        """))
    os.chmod(f"{case}/Allmesh", 0o755)
    print("mesh case", case, f"h0={h0} nxy={nxy} nzh={nzh} L={L:.4f} z=[{z0:.4f},{z1:.4f}]")


def run_case(a):
    case = os.path.join(CFD, a.out)
    mesh = os.path.join(CFD, a.mesh)
    sign = {"CCW": 1.0, "CW": -1.0}[a.rot]
    # expected flow: CCW pushes the air toward -Z (downstream = plenumMinus); CW toward +Z (downstream = plenumPlus)
    p0 = {"plenumMinus": 0.0, "plenumPlus": 0.0}
    down = a.down or ("plenumMinus" if a.rot == "CCW" else "plenumPlus")
    p0[down] = a.bp / RHO
    os.makedirs(case, exist_ok=True)
    schemes_solution(case, upwind=a.upwind)
    schemes_solution(case, upwind=a.upwind, suffix=".main")
    schemes_solution(case, suffix=".start", start=True)
    decompose_dict(case)
    w(f"{case}/constant/transportProperties", "dictionary", "transportProperties",
      f"transportModel Newtonian;\nnu {NU};\n")
    w(f"{case}/constant/turbulenceProperties", "dictionary", "turbulenceProperties",
      "simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }\n")
    w(f"{case}/constant/MRFProperties", "dictionary", "MRFProperties", f"""
    MRF1
    {{
        cellZone rotorZone;
        active yes;
        nonRotatingPatches ();
        origin (0 0 0);
        axis (0 0 1);
        omega {sign * OMEGA:.6f};      // rad/s about +Z; positive = counter-clockwise seen from +Z ({a.rot})
    }}
    """)
    opens = lambda body: "".join(f"        {p} {{ {body(p)} }}\n" for p in ("plenumMinus", "plenumPlus"))
    inc = '        #includeEtc "caseDicts/setConstraintTypes"\n'
    w(f"{case}/0.orig/U", "volVectorField", "U", f"""
    dimensions [0 1 -1 0 0 0 0];
    internalField uniform (0 0 0);
    boundaryField
    {{
{inc}{opens(lambda p: "type pressureInletOutletVelocity; value uniform (0 0 0);")}        "rotor.*" {{ type fixedValue; value uniform (0 0 0); }}
        "baffle.*" {{ type noSlip; }}
    }}
    """)
    w(f"{case}/0.orig/p", "volScalarField", "p", f"""
    dimensions [0 2 -2 0 0 0 0];
    internalField uniform 0;
    boundaryField
    {{
{inc}{opens(lambda p: f"type totalPressure; p0 uniform {p0[p]:.6f}; value uniform {p0[p]:.6f};")}        "(rotor|baffle).*" {{ type zeroGradient; }}
    }}
    """)
    w(f"{case}/0.orig/k", "volScalarField", "k", f"""
    dimensions [0 2 -2 0 0 0 0];
    internalField uniform 1e-3;
    boundaryField
    {{
{inc}{opens(lambda p: "type inletOutlet; inletValue uniform 1e-3; value uniform 1e-3;")}        "(rotor|baffle).*" {{ type kqRWallFunction; value uniform 1e-3; }}
    }}
    """)
    w(f"{case}/0.orig/omega", "volScalarField", "omega", f"""
    dimensions [0 0 -1 0 0 0 0];
    internalField uniform 10;
    boundaryField
    {{
{inc}{opens(lambda p: "type inletOutlet; inletValue uniform 10; value uniform 10;")}        "(rotor|baffle).*" {{ type omegaWallFunction; value uniform 10; }}
    }}
    """)
    w(f"{case}/0.orig/nut", "volScalarField", "nut", f"""
    dimensions [0 2 -1 0 0 0 0];
    internalField uniform 1e-4;
    boundaryField
    {{
{inc}{opens(lambda p: "type calculated; value uniform 1e-4;")}        "(rotor|baffle).*" {{ type nutUSpaldingWallFunction; value uniform 0; }}
    }}
    """)
    ringplanes = "" if a.open else """
        QringTop
        {
            type surfaceFieldValue; libs ("libfieldFunctionObjects.so");
            writeControl timeStep; writeInterval 5; writeFields false; log false;
            regionType sampledSurface; name ringTop;
            sampledSurfaceDict { type plane; planeType pointAndNormal;
                                 pointAndNormalDict { point (0 0 0.0041); normal (0 0 1); } triangulate false; }
            operation areaNormalIntegrate; fields (U);
        }
        QringBottom
        {
            $QringTop; name ringBottom;
            sampledSurfaceDict { type plane; planeType pointAndNormal;
                                 pointAndNormalDict { point (0 0 -0.0391); normal (0 0 1); } triangulate false; }
        }"""
    if a.open:      # no ring: flux through discs (tip radius / ring radius) just outside the two ends of the MRF zone
        os.makedirs(f"{case}/constant/triSurface", exist_ok=True)
        for nm in ("Tip", "Ring"):
            for side in ("Top", "Bottom"):
                shutil.copy(f"{CFD}/geometry/disc{nm}{side}.stl", f"{case}/constant/triSurface/")
                ringplanes += f"""
        Qdisc{nm}{side}
        {{
            type surfaceFieldValue; libs ("libfieldFunctionObjects.so");
            writeControl timeStep; writeInterval 5; writeFields false; log false;
            regionType sampledSurface; name disc{nm}{side};
            sampledSurfaceDict {{ type sampledTriSurfaceMesh; surface disc{nm}{side}.stl; source cells; interpolate false; }}
            operation areaNormalIntegrate; fields (U);
        }}"""
    w(f"{case}/system/controlDict", "dictionary", "controlDict", f"""
    application simpleFoam;
    startFrom latestTime; startTime 0; stopAt endTime; endTime {a.end}; deltaT 1;
    writeControl timeStep; writeInterval {a.write}; purgeWrite 2;
    writeFormat binary; writePrecision 8; writeCompression off;
    timeFormat general; timePrecision 6; runTimeModifiable true;
    functions
    {{
        QplenumMinus          // sum(phi) on the -Z plenum boundary: > 0 means the air LEAVES toward -Z
        {{
            type surfaceFieldValue; libs ("libfieldFunctionObjects.so");
            writeControl timeStep; writeInterval 1; writeFields false; log false;
            regionType patch; name plenumMinus; operation sum; fields (phi);
        }}
        QplenumPlus {{ $QplenumMinus; name plenumPlus; }}{ringplanes}
        forcesRotor
        {{
            type forces; libs ("libforces.so");
            writeControl timeStep; writeInterval 1; log false;
            patches ("rotor.*"); rho rhoInf; rhoInf {RHO}; CofR (0 0 0);
        }}
        solverInfo
        {{
            type solverInfo; libs ("libutilityFunctionObjects.so");
            writeControl timeStep; writeInterval 1; fields (U p k omega);
        }}
        yPlus {{ type yPlus; libs ("libfieldFunctionObjects.so"); writeControl writeTime; log false; }}
        #include "sampling"
    }}
    """)
    w(f"{case}/system/sampling", "dictionary", "sampling", """
    // raw data for plotting, written at every write time (only the last one is kept by the run script)
    planes
    {
        type surfaces; libs ("libsampling.so");
        writeControl writeTime;
        surfaceFormat raw;
        interpolationScheme cellPoint;
        fields (U p k nut);
        surfaces
        (
            planeY0   { type plane; planeType pointAndNormal;      // y = 0.2 mm (y = 0 lies on cell faces)
                        pointAndNormalDict { point (0 0.0002 0); normal (0 1 0); }
                        bounds (-0.45 -1 -0.70) (0.45 1 0.70); triangulate false; interpolate true; }
            planeX0   { type plane; planeType pointAndNormal;      // x = 0.2 mm: this plane cuts through two blades
                        pointAndNormalDict { point (0.0002 0 0); normal (1 0 0); }
                        bounds (-1 -0.45 -0.70) (1 0.45 0.70); triangulate false; interpolate true; }
            planeZexitMinus { type plane; planeType pointAndNormal;  // 1 mm outside the -Z end of the ring
                        pointAndNormalDict { point (0 0 -0.0411); normal (0 0 1); }
                        bounds (-0.20 -0.20 -1) (0.20 0.20 1); triangulate false; interpolate true; }
            planeZexitPlus { type plane; planeType pointAndNormal;   // 1 mm outside the +Z end of the ring
                        pointAndNormalDict { point (0 0 0.0061); normal (0 0 1); }
                        bounds (-0.20 -0.20 -1) (0.20 0.20 1); triangulate false; interpolate true; }
        );
    }
    planesVTK { $planes; surfaceFormat vtk; }
    lines
    {
        type sets; libs ("libsampling.so");
        writeControl writeTime;
        setFormat raw;
        interpolationScheme cellPoint;
        fields (U p);
        sets
        (
            exitMinusX { type uniform; axis x; start (-0.20 0.0002 -0.0411); end (0.20 0.0002 -0.0411); nPoints 401; }
            exitMinusY { type uniform; axis y; start (0.0002 -0.20 -0.0411); end (0.0002 0.20 -0.0411); nPoints 401; }
            exitPlusX  { type uniform; axis x; start (-0.20 0.0002 0.0061); end (0.20 0.0002 0.0061); nPoints 401; }
            exitPlusY  { type uniform; axis y; start (0.0002 -0.20 0.0061); end (0.20e-3 0.20 0.0061); nPoints 401; }
            axis       { type uniform; axis z; start (0.0002 0.0002 -0.66); end (0.0002 0.0002 0.64); nPoints 651; }
        );
    }
    """)
    # link the decomposed mesh, copy the start fields
    src0 = os.path.join(CFD, a.init) if a.init else None
    for i in range(NPROC):
        pd = f"{case}/processor{i}"
        os.makedirs(pd, exist_ok=True)
        if not os.path.exists(f"{pd}/constant"):
            os.symlink(os.path.relpath(f"{mesh}/processor{i}/constant", pd), f"{pd}/constant")
        if os.path.isdir(f"{pd}/0"):
            shutil.rmtree(f"{pd}/0")
        if src0:                                   # restart from the latest time of another run
            times = sorted((float(t), t) for t in os.listdir(f"{src0}/processor{i}") if t.replace(".", "").isdigit())
            shutil.copytree(f"{src0}/processor{i}/{times[-1][1]}", f"{pd}/0")
            for junk in ("uniform", "yPlus"):
                jp = f"{pd}/0/{junk}"
                shutil.rmtree(jp) if os.path.isdir(jp) else (os.remove(jp) if os.path.exists(jp) else None)
            # reset the total pressures of the open boundaries in the (binary) p file: the patch entries are text
            import re
            b = open(f"{pd}/0/p", "rb").read()
            for patch, val in p0.items():
                b, nsub = re.subn(rb"(" + patch.encode() + rb"\s*\{[^}]*?p0\s+uniform\s+)[-0-9.eE+]+;",
                                  lambda mo: mo.group(1) + f"{val:.6f};".encode(), b, count=1)
                assert nsub == 1, f"p0 of {patch} not found in {pd}/0/p"
            open(f"{pd}/0/p", "wb").write(b)
        else:
            shutil.copytree(f"{case}/0.orig", f"{pd}/0")
    with open(f"{case}/Allrun", "w") as fh:
        nstart = 0 if a.init else a.nstart
        fh.write(textwrap.dedent(f"""\
        #!/bin/bash
        # simpleFoam on {NPROC} cores, continues from the latest time.  Usage: ./Allrun [endTime]
        cd "$(dirname "$0")" && export WM_PROJECT_DIR=/usr/share/openfoam
        [ -n "$1" ] && sed -i "s/endTime [0-9]*;/endTime $1;/" system/controlDict
        # scripts/libsha1shim.so: work-around for the broken dictionary digest of this OpenFOAM build (see sha1shim.c)
        export LD_PRELOAD="$(cd ../../scripts && pwd)/libsha1shim.so"
        MPI="mpirun --allow-run-as-root --oversubscribe -x LD_PRELOAD -np {NPROC} simpleFoam -parallel"
        END=$(grep -o "endTime [0-9]*" system/controlDict | cut -d" " -f2)
        if [ ! -e log.simpleFoam ] && [ "{nstart}" -gt 0 ]; then      # fresh start: {nstart} robust first-order iterations
            cp system/fvSchemes.start system/fvSchemes; cp system/fvSolution.start system/fvSolution
            sed -i "s/endTime [0-9]*;/endTime {nstart};/; s/writeInterval [0-9]*; purgeWrite/writeInterval {nstart}; purgeWrite/" system/controlDict
            $MPI >> log.simpleFoam 2>&1
            sed -i "s/endTime [0-9]*;/endTime $END;/; s/writeInterval [0-9]*; purgeWrite/writeInterval {a.write}; purgeWrite/" system/controlDict
        fi
        cp system/fvSchemes.main system/fvSchemes; cp system/fvSolution.main system/fvSolution
        $MPI >> log.simpleFoam 2>&1
        echo RUN_DONE >> log.simpleFoam
        """))
    os.chmod(f"{case}/Allrun", 0o755)
    print("run case", case, a.rot, "bp", a.bp, "Pa on", down)


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
m = sub.add_parser("mesh"); m.add_argument("--h0", type=float, required=True); m.add_argument("--out", required=True)
m.add_argument("--open", action="store_true")
r = sub.add_parser("run"); r.add_argument("--mesh", required=True); r.add_argument("--out", required=True)
r.add_argument("--rot", choices=["CCW", "CW"], required=True); r.add_argument("--bp", type=float, default=0.0)
r.add_argument("--down", default=None); r.add_argument("--end", type=int, default=600)
r.add_argument("--write", type=int, default=100); r.add_argument("--init", default=None)
r.add_argument("--upwind", action="store_true"); r.add_argument("--open", action="store_true")
r.add_argument("--nstart", type=int, default=60)
a = ap.parse_args()
mesh_case(a) if a.cmd == "mesh" else run_case(a)
