import numpy as np
from PIL import Image
class obj: # drawing that will be drawable on the screen 
    rotBeforeUpdate = 0.1
    slopeChangeBeforeUpdate = 0.2
    def __init__(self, spritePath, size, rotation, pos):
        self.vecSprite, self.colSprite = self.loadSprite(spritePath, size)
        self.rotation = rotation
        self.pos = pos

        self.updateVecRotation()


    def getRotVec(self):
        return np.array([np.cos(self.rotation), np.sin(self.rotation)])


    def rotateVector(self, vec, rad):

        c, s = np.cos(rad), np.sin(rad)
        rotx = vec[:, 0] * c - vec[:, 1] * s
        roty = vec[:, 0] * s + vec[:, 1] * c
        return np.column_stack((rotx, roty))
    

    def updateScreenSprite(self):
        if len(self.squashVecSprite) == 0:
            self.screenSprite = np.ones((1, 1, 3), dtype=float)*255
            return

        min_xy = self.squashVecSprite.min(axis=0)
        shifted = np.round(self.squashVecSprite - min_xy).astype(int)

        width, height = shifted.max(axis=0) + 1
        self.screenSprite = np.ones((height, width, 3), dtype=float)*255
        self.screenSprite[shifted[:, 1], shifted[:, 0]] = self.colSprite
    

    def loadSprite(self, path, size):
        if path is not None:
            with Image.open(path) as img:
                img = img.convert('RGBA')

                w, h = img.size

                ph = size*(h/w)

                resized_img = img.resize((size, ph), Image.Resampling.LANCZOS)
                
                img_np = np.array(resized_img)
                
                vecs = []
                colors = []
                for y in range(ph):
                    for x in range(size):
                        r, g, b, a = img_np[y, x]
                        if a>=200:
                            vecs.append(np.array([x,y]).astype(float)-self.spriteCenter)
                            colors.append(np.array([r,g,b]).astype(float))
                        
                        

                return np.array(vecs), np.array(colors)
        else:
            return [], []
    def update(self,playerList):
        if self.hp<0:
            self.alive = False


class phob(obj):#physics object
    def __init__(self, speed, pos, mass, spritePath, xsize, ysize, rotation):
        super.__init__(spritePath, xsize, ysize, rotation, pos)
        self.speed = speed
        self.pos = pos #player position
        self.mass = mass



class sphere(phob):
    density = 10
    def __init__(self, speed, pos, mass, spritePath, xsize, ysize, rotation, radius):
        self.radius = radius
        self.mass = (4/3)*np.pi*radius**3