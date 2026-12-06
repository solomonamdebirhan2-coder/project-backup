
import numpy
arr=numpy.array([1,3 ,4,8,9,0,5])
print(arr)
import numpy as np
arr=np.array([1,2,4,5,6,7])
print(arr)
import numpy as np
print(np.__version__)
print(type(arr))
arr = np.array((1, 2, 3, 4, 5))

print(arr) 

arr = np.array(42)

print(arr) 
# the abave is all about one dimention arry
# next is 2d array
arr = np.array([[1, 2, 3], [4, 5, 6]])

print(arr) 

print('2nd element on 1st row: ', arr[0, 1]) 
print(arr[1,1])
# and all so we can ceat 3d
arr = np.array([[[1, 2, 3], [4, 5, 6]], [[1, 2, 3], [4, 5, 6]]])


print(arr) 

print('2nd element on 3rd row: ', arr[0, 1,2]) 


a = np.array(42)
b = np.array([1, 2, 3, 4, 5])
c = np.array([[1, 2, 3], [4, 5, 6]])

d = np.array([[[1, 2, 3], [4, 5, 6]], [[1, 2, 3], [4, 5, 6]]])
#print(np.a[1])
print(a.ndim)
print(b.ndim)
print(c.ndim)
print(d.ndim) 
arr = np.array([1, 2, 3, 4], ndmin=5)

print(arr)
print('number of dimensions :', arr.ndim) 
import numpy as np

arr = np.array([1, 2, 3, 4])

print(arr[2] + arr[3])