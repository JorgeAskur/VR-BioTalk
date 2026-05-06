import multiprocessing
import cloudComPy as cc                                                # import the CloudComPy module
import cloudComPy.PoissonRecon
import open3d as o3d
from tqdm import tqdm
import numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon
import os


cc.initCC()                                                            # to do once before dealing with plugins

class Plot:
    id = ""
    date = ""
    number_of_plants = 0
    phenotype = ""
    height = 0
    avg_width = 0
    avg_length = 0
    avg_convex_hull = 0
    avg_projected_area = 0
    avg_leaf_area = 0
    avg_leaf_area_index = 0

    plant_ids = []

    def save_plot(self, path):
        with open(path, "w") as file:
            file.write("ID: " + self.id + "\n")
            file.write("Date: " + self.date + "\n")
            file.write("Number of plants: " + str(self.number_of_plants) + "\n")
            file.write("Phenotype: " + self.phenotype + "\n")
            file.write("Height: " + str(self.height) + "\n")
            file.write("Width: " + str(self.avg_width) + "\n")
            file.write("Length: " + str(self.avg_length) + "\n")
            file.write("Convex hull: " + str(self.avg_convex_hull) + "\n")
            file.write("Projected area: " + str(self.avg_projected_area) + "\n")
            file.write("Total leaf area: " + str(self.avg_leaf_area) + "\n")
            file.write("Leaf area index: " + str(self.avg_leaf_area_index) + "\n")
            file.write("Plant IDs: " + str(self.plant_ids) + "\n")

def pc_to_mesh(cloud):
    if (cc.isPluginPoissonRecon()):
        cc.computeNormals([cloud])                                        # compute normals
        mesh = cc.PoissonRecon.PR.PoissonReconstruction(pc = cloud, threads=multiprocessing.cpu_count(), withColors = True, density = True)    # create a mesh from the point cloud
        
        # filter the q1 and q3 of the density scalar field
        sfc = mesh.getChild(0).getScalarField(0)
        mean, variance = sfc.computeMeanAndVariance()

        std_dev = variance ** 0.5

        q1 = mean - 1.5 * std_dev
        q3 = mean + 1.5 * std_dev
        # filter the mesh by the q1 and q3 of the density scalar field
        mesh = cc.filterBySFValue(q1, q3, mesh)

        return mesh

def fit_cylinder(cloud):
    if (cc.isPluginRANSAC_SD()):
        params = cc.RANSAC_SD.RansacParams()
        params.setPrimEnabled(cc.RANSAC_SD.RANSAC_PRIMITIVE_TYPES.RPT_PLANE, False)
        params.setPrimEnabled(cc.RANSAC_SD.RANSAC_PRIMITIVE_TYPES.RPT_CYLINDER, True)
        params.setPrimEnabled(cc.RANSAC_SD.RANSAC_PRIMITIVE_TYPES.RPT_SPHERE, False)
        params.setPrimEnabled(cc.RANSAC_SD.RANSAC_PRIMITIVE_TYPES.RPT_CONE, False)
        params.setPrimEnabled(cc.RANSAC_SD.RANSAC_PRIMITIVE_TYPES.RPT_TORUS, False)

        points = cloud.size()
        nSupport = 0.1
        params.supportPoints = round(points * nSupport)
        params.allowFitting = True
        params.optimizeForCloud(cloud)

        #print(params.epsilon, params.bitmapEpsilon
        while True:
            params.supportPoints = round(points * nSupport)
            meshes, _ = cc.RANSAC_SD.computeRANSAC_SD(cloud, params)

            for mesh in meshes:
                if mesh.isA(cc.CC_TYPES.CYLINDER):
                    return mesh
            nSupport = nSupport * 0.5
            if nSupport < 0.001:
                return None

def get_plots(dataset_path):
    plots = {}
    for path in sorted(os.listdir(dataset_path)):
        if ".bin" in path or ".ply" in path or ".txt" in path:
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
        plots[plot].append(os.path.join(dataset_path, path))
        
        print("Phenotype: %s, Plot: %s, ID: %s" % (phenotype, plot, id))
    return plots

def getConvexHull(path):
    cloud = o3d.io.read_point_cloud(path)
    if cloud.is_empty():
        print("Empty cloud")
    else:
        hull, _ = cloud.compute_convex_hull()
        hullVolume = hull.get_volume()
    return hullVolume

def getProjectedArea(path):
    cloud = o3d.io.read_point_cloud(path)
    projectedArea = 0
    if cloud.is_empty():
        print("Empty cloud")
    else:
        points = np.asarray(cloud.points)
        projected = points[:, :2]  # Project to XY plane

        hull = ConvexHull(projected)
        hull_coords = projected[hull.vertices]
        polygon = Polygon(hull_coords)
        projectedArea = polygon.area
    return projectedArea

def getTotalLeafArea(cloud):
    leafArea = 0

    mesh = pc_to_mesh(cloud)
    if mesh:
        leafArea = mesh.computeMeshArea()
    else:
        print("Mesh is None")
    return leafArea

def extract_plot_data(plot_name, paths, dataset_path):
    plot = Plot()
    plot.id = plot_name
    plot.date = "2022-06-08"
    plot.plant_ids = []

    for path in paths:
        print("Processing %s" % path)
        temp_path = path.replace(dataset_path, "").replace("\\", "").replace("/", "")
        phenotype = temp_path.split("_")[0]
        if phenotype == "PI":
            phenotype += temp_path.split("_")[1]
            id = temp_path.split("_")[3]
        else:
            id = temp_path.split("_")[2]
        plot.plant_ids.append(id)

        if plot.phenotype == "":
            plot.phenotype = phenotype
        elif plot.phenotype != phenotype:   
            print("Phenotype mismatch: %s vs %s" % (plot.phenotype, phenotype))

        for file in os.listdir(path):
            file = os.path.join(path, file)
            if "full" in file:
                plot.number_of_plants += 1
                individual = cc.loadPointCloud(file, mode=cc.CC_SHIFT_MODE.AUTO)
                bbmin = individual.getOwnBB().minCorner()
                bbmax = individual.getOwnBB().maxCorner()
                width = bbmax[0] - bbmin[0]
                length = bbmax[1] - bbmin[1]
                height = bbmax[2] - bbmin[2]

                if abs(width) > 1000 or abs(length) > 1000 or abs(height) > 1000 or individual.size() < 100:
                    print("Empty cloud")
                    continue
                else:
                    plot.height = max(height, plot.height)
                    plot.avg_width += width
                    plot.avg_length += length
                    plot.avg_convex_hull += getConvexHull(file)
                    plot.avg_projected_area += getProjectedArea(file)
                    
                    leaf_area = getTotalLeafArea(individual)
                    plot.avg_leaf_area += leaf_area
                    plot.avg_leaf_area_index += leaf_area / (width * length)
    
    if plot.number_of_plants != 0:
        plot.avg_width /= plot.number_of_plants
        plot.avg_length /= plot.number_of_plants
        plot.avg_convex_hull /= plot.number_of_plants
        plot.avg_projected_area /= plot.number_of_plants
        plot.avg_leaf_area /= plot.number_of_plants
        plot.avg_leaf_area_index /= plot.number_of_plants

    plot.save_plot("traits_" + plot.id + ".txt")

def main():
    dataset_path = ""

    plots = get_plots(dataset_path)
    print(plots)
    
    for plot_name, paths in plots.items():
        extract_plot_data(plot_name, paths, dataset_path)
        print("Plot %s processed" % plot_name)

if __name__ == "__main__":
    main()