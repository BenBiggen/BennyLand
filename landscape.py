import numpy as np
import pygame

print("Benjamin ukter rart")
"""
contains the scalar fields that the world is built up of. Was originally planning to add more meshes 
and more complexity to the landscape (like a gore mesh for the rats)
but didnt want to add unnecessary complexity before friday 

"""


class chunk: #craetes the scalar field that defines the terrain
    def __init__(self, vectors, res):
        self.scalarField = self.summonVectorField(vectors, res)
        self.goreField = np.full((res,res,3),255)


    def lerp(self, x):#smoothing function 
        return 6 * x**5 - 15 * x**4 + 10 * x**3

    def summonVectorField(self, vectors, cellRes):#fancy perlin noise solution
        cells = 1
        deg_bl, deg_br, deg_tl, deg_tr = vectors#vectors/angles decide the outcome, one vector for each corner, so the tiles affect each other

        mesh = np.zeros((cellRes * cells, cellRes * cells))

        for y in range(cells * cellRes):#wont bore you with the math, but we make a matrix and fill it in with values
            for x in range(cells * cellRes):
                cellPX = (x % cellRes) / cellRes
                cellPY = (y % cellRes) / cellRes
                vecPos = np.array([cellPX, cellPY])

                bl = np.array([np.cos(deg_bl), np.sin(deg_bl)])
                blS = np.dot(vecPos - np.array([0, 0]), bl)

                br = np.array([np.cos(deg_br), np.sin(deg_br)])
                brS = np.dot(vecPos - np.array([1, 0]), br)

                tl = np.array([np.cos(deg_tl), np.sin(deg_tl)])
                tlS = np.dot(vecPos - np.array([0, 1]), tl)

                tr = np.array([np.array([np.cos(deg_tr), np.sin(deg_tr)])])[0]
                trS = np.dot(vecPos - np.array([1, 1]), tr)

                u = self.lerp(cellPX)
                v = self.lerp(cellPY)

                botPos = blS + u * (brS - blS)
                topPos = tlS + u * (trS - tlS)

                finalVal = botPos + v * (topPos - botPos)
                mesh[y][x] = finalVal
        return mesh


"""
Containing the entire world that the player inhabits
"""


class map:
    xPadding = 5
    lowestLight = 0.1
    lazerStep = 0.75
    ratSpawnableLight = 75

    def __init__(self, cRes = 10, seed = 1337, maxHeight = 40, renderDistance = np.array([30,30]), following = None, simulationPadding = 20):
        self.following = following#main character
        self.renderDist = renderDistance#the part of the screen you see
        self.simPad = simulationPadding
        self.cRes = cRes  # chunk Resolution

        self.chunks = {}#the actual scalar fields are stored here with the structure chunkPosition (x,y) : scalar field/chunk
        self.angles = {}#the angles that decide the scalar outcome. Because angles affect neighbouring cells we have to save them
        self.seed = seed
        self.maxHeight = maxHeight#decides how much a slope is multiplied, otherwise pretty useless
        self.padVector = np.array([self.simPad, self.simPad]).astype(int)

    """
    this is traight from AI, i just needed a way to retreive random, 
    but deterministic values from x, y coordinates. Apparently its solution was
    to create an entirely new seed by hashing the seed, x and y. 
    Hashing, as far as i can gather, is some voodo thing where your computer gives the
    same value for the same inputs. This can then be used as the seed that generates the 
    random, deterministic values.
    """
        
    def getRandom(self, x : int, y : int) -> float:
        combined_seed = abs(hash((self.seed, x, y))) % (2**32)
        rng = np.random.default_rng(seed=combined_seed)
        return rng.random()

    """
    I also stole this from AI, not because i couldnt have made it myself, but because
    slicing is such a finnicky thing to deal with. 
    So i will desribe in detail to clear my name (another point of redemption is that 
    i came up with the slicing idea myself and simply needed a good solution for 
    limiting the slicing within list boundaries)

    Essentially the function takes a larger 2D array, a smaller array, and summs/multiplies 
    the smaller one onto the bigger one from a position within the big array.
    In paractise i use this to paste py characters or light into the big array

    """


    def pasteCharacter(
        self,
        big_array: np.ndarray,
        small_array: np.ndarray,
        pos: tuple[int, int],
        summ: bool = False,
    ) -> np.ndarray:
        
        target = big_array#the AI wished to copy the list, but i thought we might as well mutate in place
        x, y = int(round(pos[0])), int(round(pos[1]))

        #the dimensions of the different arrays
        h, w = small_array.shape[:2]
        big_h, big_w = target.shape[:2]


        #here we find the chunk of the big array that will get summed into

        big_y1 = max(0, y)#when the character dissaperars into the bottom corner it stops at 0
        big_x1 = max(0, x)

        big_y2 = min(big_h, y + h)#when the character dissapears into the top corner it stops at the boundaries
        big_x2 = min(big_w, x + w)
        
        """
        in the event that the character is completely out of bounds, the
        coordinates that close off the character area become inverted. 
        I dont think i need this though, since all my charcters are first checked if they
        fit within the bounds
        """

        if big_y1 >= big_y2 or big_x1 >= big_x2:
            return target

        #this is to make sure that the character is cut correctly when part of it is out of bounds
        small_y1 = big_y1 - y
        small_y2 = small_y1 + (big_y2 - big_y1)
        small_x1 = big_x1 - x
        small_x2 = small_x1 + (big_x2 - big_x1)

        #now that we have the appropriate dimensions for each area that should be manipulated we sum/multiply
        if summ:#i need this to differantiate between light...
            target[big_y1:big_y2, big_x1:big_x2] += small_array[
                small_y1:small_y2, small_x1:small_x2
            ]
        else:#...and adding characters that dont give off light
            target[big_y1:big_y2, big_x1:big_x2] *= small_array[
                small_y1:small_y2, small_x1:small_x2
            ]/255
            
        return target

    """
    this is a highly inneficient code that i wrote quickly. It basically
    does the same thing as in the draw function, but only for single coordinates.
    this also makes my life easier when it comes to manipulating the pieces.
    This code therefore manipulates and retrieves information in one run
    """
    def addGore(self, x : int, y : int, color : np.ndarray, isBlood):
        posx = x%self.cRes#gets the local position within the chunk
        posy = y%self.cRes
        
        chunkx = x//self.cRes#gets the global chunk position
        chunky = y//self.cRes

        _,gore = self.getChunk(np.array([chunkx,chunky]))#extracts chunk information
        if isBlood:
            gore[posy,posx] += color
        else:
            gore[posy,posx] = color
        
        

    def getHeight(self, x : int, y : int, changes : float = 0 , wishedHeight : float = 0) -> float:

        posx = x%self.cRes#gets the local position within the chunk
        posy = y%self.cRes
        
        chunkx = x//self.cRes#gets the global chunk position
        chunky = y//self.cRes

        chunk,_ = self.getChunk(np.array([chunkx,chunky]))#extracts chunk information
        
        val = chunk[posy,posx]#gets the local value
        if changes != 0:#changes siginifies how much the value can be tweaked
            
            neededChange = wishedHeight-val

            #constraints the amount removed to reach the goal after the "mining efficiency"
            chunk[posy,posx] += np.clip(neededChange, -changes,changes)

        return  val #returns the height


    """
    retrieves the map for the player 
    """
                


    def getHeightTexture(self, A, H):#A and H, is the pitch and yaw of the sun


        #pos is the player because the map is drawn around the player 
        pos = np.round(self.following.pos).astype(int)

        #this then lets us calculate the final offset of each individual inside the map
        baseOffset = self.renderDist // 2 + self.padVector - pos
        

        """
        this chunk of code has undergone plenty of optimization.
        First i messed around with for loops, but then i started using
        numpy arrays to their full extent.

        """

        lowestPos = pos - self.renderDist // 2-self.padVector#min/max of the screen
        maximumPos = pos + self.renderDist // 2+self.padVector


        startx = lowestPos[0]%self.cRes
        starty = lowestPos[1]%self.cRes

        scx = lowestPos[0]//self.cRes#these decide the chunks that should be used
        ecx = maximumPos[0]//self.cRes

        scy = lowestPos[1]//self.cRes
        ecy = maximumPos[1]//self.cRes



        goreRows = []

        rows = []#assembely
        for cy in range(scy,ecy+1):


            goreCollumns = []
            collumns = []

            for cx in range(scx,ecx+1):
                height, gore = self.getChunk(np.array([cx,cy]))

                goreCollumns.append(gore)
                collumns.append(height)
                
            goreRows.append(np.hstack(goreCollumns))
            rows.append(np.hstack(collumns))#rows are created

        bulk = np.vstack(rows)#rows are combined into full grid
        
        width = maximumPos[0]-lowestPos[0]+1
        height = maximumPos[1]-lowestPos[1]+1


        comArr = bulk[starty : starty+height, startx : startx+width]#cut out the relevant piece
        
        finYSize, finXSize = np.shape(comArr) 

        
        tilemap = np.full((finYSize, finXSize, 3), 255.0)#the tilemap is the FINAL screen. It contains vectorized colours starting at full white


        


        #this mesh makes the tall spots have much light, and the low ones low light. The arcsin makes the strength swing a lot when approaching the extremes
        heightScaler = np.arcsin(np.clip(comArr,-1.0,1.0))/np.pi+0.5

        comArr *= self.maxHeight
    
        dx, dy = np.gradient(comArr)

        #calculates the light after the angle from the sun
        val = (-dx*np.sin(A)*np.cos(H)-dy*np.cos(A)*np.cos(H)+np.sin(H))/np.sqrt(dx**2+dy**2+1)
        
        shade = val * heightScaler
        tilemap *= shade[:, :, None]

        texture_surface = pygame.surfarray.make_surface(tilemap)


        

    def getChunk(self, pos):#handles creation of new chunks and finding old ones
        bl = pos
        br = tuple(bl + np.array([1, 0]))#the possible vector coordinates that will be created if it is a new chunk
        tl = tuple(bl + np.array([0, 1]))
        tr = tuple(bl + np.array([1, 1]))
        bl = tuple(bl)

        if not bl in self.chunks:
            anglePoses = [bl, br, tl, tr]
            angles = []
            for anglePos in anglePoses:
                if anglePos not in self.angles:#adds random rotation to each vector
                    self.angles[anglePos] = self.getRandom(anglePos[0], anglePos[1]) * np.pi * 2

                angles.append(self.angles[anglePos])

            #adds new chunk based off angles
            self.chunks[bl] = chunk(angles, self.cRes)

        c = self.chunks[bl]
        return c.scalarField, c.goreField#retrieves new or old scalar field from the coordinate

