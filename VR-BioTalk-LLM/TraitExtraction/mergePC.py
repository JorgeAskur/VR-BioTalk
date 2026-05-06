#!/usr/bin/env python3
import cloudComPy as cc                                                # import the CloudComPy module
import cloudComPy.PoissonRecon
import multiprocessing
import os

dataset_path = ""
clouds = []
meshes = []

def pc_to_mesh(cloud):
    if (cc.isPluginPoissonRecon()):
        cc.computeNormals([cloud])                                        # compute normals
        mesh = cc.PoissonRecon.PR.PoissonReconstruction(pc = cloud, threads=multiprocessing.cpu_count(), withColors = True, density = True)    # create a mesh from the point cloud
        return mesh

def get_plots(dataset_path=dataset_path):
    plots = {}
    for path in sorted(os.listdir(dataset_path)):
        if ".bin" in path:
            continue
        phenotype = path.split("_")[0]
        if phenotype == "PI":
            phenotype += path.split("_")[1]
            plot = path.split("_")[2]
            id = path.split("_")[3]
        else:
            plot = path.split("_")[1]
            id = path.split("_")[2]

        if plot not in plots:
            plots[plot] = []
        plots[plot].append(path)
        
        print("Phenotype: %s, Plot: %s, ID: %s" % (phenotype, plot, id))
    return plots
        
plots = get_plots()
print(plots)

mergedName = "2022_05_17_merged_downsampled_{type}_{plot}.ply"

i = 0
for plot, paths in plots.items():
    for path in paths:
        path = os.path.join(dataset_path, path)
        if os.path.isdir(path) and "_" in path:
            print("Merging clouds")
            print("Plot: ", plot)
            for file in os.listdir(path):
                file = os.path.join(path, file)
                if "combined" in file:
                    if i != 0:
                        cloud = cc.loadPointCloud(file, mode=cc.CC_SHIFT_MODE.XYZ, x=shift[0], y=shift[1], z=shift[2])
                    else:
                        cloud = cc.loadPointCloud(file, mode=cc.CC_SHIFT_MODE.AUTO)
                        shift  = cloud.getGlobalShift()
                    bbmin = cloud.getOwnBB().minCorner()
                    bbmax = cloud.getOwnBB().maxCorner()

                    if abs(bbmax[0] - bbmin[0]) > 1000 or abs(bbmax[1] - bbmin[1]) > 1000 or abs(bbmax[2] - bbmin[2]) > 1000:
                        meshes.append(cc.ccPlane(1,1))
                        cloud = cc.ccPointCloud()
                        cloud.addPoint((0,0,0))
                        cloud.addPoint((0,1,0))
                        cloud.addPoint((1,0,0))
                        cloud.addPoint((1,1,0))
                        clouds.append(cloud)
                        print("Empty cloud")
                    else:    
                        refCloud = cc.CloudSamplingTools.subsampleCloudRandomly(cloud, 5000)
                        (spatialCloud, res) = cloud.partialClone(refCloud)
                        clouds.append(spatialCloud)
                        meshes.append(pc_to_mesh(spatialCloud))
                    i += 1
            print("Number of clouds: ", len(clouds))

    merged_cloud = cc.MergeEntities(clouds)
    cc.SavePointCloud(merged_cloud, os.path.join(dataset_path, mergedName.format(type="cloud", plot=plot)))
    print("Saved %s" % os.path.join(dataset_path, mergedName.format(type="mesh", plot=plot)))
    clouds = []
    meshes = []